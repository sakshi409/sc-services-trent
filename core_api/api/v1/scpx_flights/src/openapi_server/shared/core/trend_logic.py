from fastapi_pagination.ext.sqlalchemy import paginate
from .search_id import get_search_id, get_app_name
import sqlalchemy
from sqlalchemy import func, union_all, case
from sqlalchemy.orm import Session
import json
import enum
from datetime import date, datetime, timedelta
from openapi_server.shared.models.model_files import ModelCoeff, SeasonDefinition
from openapi_server.shared.models.currency_lookup import ScCurrencyLookup
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.infare_request import SearchRequest,ScfiTrendResponse, scfiTrendAvailabilityResponse
from openapi_server.shared.models.infare_request import ScfiPriceResponse
from openapi_server.shared.core.infare_model_scoring import data_scoring, model_version_logic, stops_list_func, model_version_logic_new
from openapi_server.shared.core.airline_list_function import fetch_airline_list, airline_list_intersection
from openapi_server.models.search_class_enum import SearchClassEnum 
from openapi_server.models.aggregate_level_enum import AggregateLevelEnum 
from openapi_server.shared.core.prediction_adjustment_logic import prediction_adjustment_response, get_all_prices, get_model_coefficients, get_all_prices_round_trip_spl, get_unique_model_coeff_data
from openapi_server.shared.core.twai_request import sc_twai_response
import random, sys, logging, os
from dateutil.relativedelta import relativedelta
import numpy as np
import requests
from collections import defaultdict
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)
availability_executor = ThreadPoolExecutor(max_workers=3)

try:
    from openapi_server.shared.models.database import SessionLocal
except ImportError:
    logger.critical("Could not import SessionLocal from openapi_server.shared.models.database. Background thread will fail.")
    SessionLocal = None

RESULTCOUNT = int(os.getenv("RESULT_COUNT", "20"))
# origin_config_env = os.getenv("ORIGIN_DESTINATIONS_CONFIG")
origin_to_region = os.getenv("ORIGIN_TO_REGION")
region_to_origins = os.getenv("REGION_TO_ORIGINS")
CONFIG_PATH = "/app/config/ORIGIN_DESTINATIONS_CONFIG.json"
try:
    if not os.path.exists(CONFIG_PATH):
        raise RuntimeError(f"{CONFIG_PATH} not found in container")

    with open(CONFIG_PATH) as f:
        ORIGIN_DESTINATIONS_CONFIG = json.load(f)

    logger.info("ORIGIN_DESTINATIONS_CONFIG loaded successfully")
except Exception as e:
    logger.error(f"Error loading ORIGIN_DESTINATIONS_CONFIG: {e}")
    ORIGIN_DESTINATIONS_CONFIG = {}

try:
    if origin_to_region and os.path.exists(origin_to_region):
        # The env var points to a file path
        with open(origin_to_region, "r") as f:
            ORIGIN_TO_REGION_CONFIG = json.load(f)
    else:
        with open("C:/Users/lenovo/Desktop/Seatcash/sc-services/ORIGIN_TO_REGION_CONFIG.json") as f:
            ORIGIN_TO_REGION_CONFIG = json.load(f)
except Exception as e:
    logger.error(f"Error loading ORIGIN_TO_REGION_CONFIG: {e}")
    ORIGIN_TO_REGION_CONFIG = {}

try:
    if region_to_origins and os.path.exists(region_to_origins):
        # The env var points to a file path
        with open(region_to_origins, "r") as f:
            REGION_TO_ORIGINS_CONFIG = json.load(f)
    else:
        with open("C:/Users/lenovo/Desktop/Seatcash/sc-services/REGION_TO_ORIGINS_CONFIG.json") as f:
            REGION_TO_ORIGINS_CONFIG = json.load(f)
except Exception as e:
    logger.error(f"Error loading REGION_TO_ORIGINS_CONFIG: {e}")
    REGION_TO_ORIGINS_CONFIG = {}

headers = {
    "Content-Type": "application/json",
    "Accept": "application/json"
}

search_class_config ={
    "E": "Y",
    "B": "C",
    "F": "F",
    "P": "W"
}

reverse_search_class_config = {'Y': 'E', 'C': 'B', 'F': 'F', 'W': 'P'}

MIN_FARE_USD = 9.99
MAX_FARE_USD_ONE_WAY = {
    "E": 4999.0,
    "P": 19999.0,
    "B": 49999.0,
    "F": 99999.0,
}

# Decide if a fare is within allowed outlier bounds for the given cabin/itinerary type.
def _is_within_outlier_bounds(amount: float, cabin: str, is_one_way: int) -> bool:
    if amount < MIN_FARE_USD:
        return False
    max_base = MAX_FARE_USD_ONE_WAY.get(cabin)
    if max_base is None:
        return True  # fallback: no max bound when cabin is unknown
    max_allowed = max_base if is_one_way else max_base * 2
    return amount <= max_allowed

# Ensure predictionMin <= predictionAvg <= predictionMax after scaling.
def _normalize_pred_triplet(pred_min: float, pred_avg: float, pred_max: float):
    ordered = sorted([pred_min, pred_avg, pred_max])
    return ordered[0], ordered[1], ordered[2]

# Calculate the slope
def calculate_slope(y):
    n = len(y)
    if n <= 1:
        return 0.0

    mean_x = sum(range(n)) / n
    mean_y = sum(y) / n
    numerator = sum((i - mean_x) * (y[i] - mean_y) for i in range(n))
    denominator = sum((i - mean_x) ** 2 for i in range(n))

    if denominator == 0:
        return 0.0

    slope = numerator / denominator
    return slope

# Calculate the volatility index
def calculate_volatility_index(y):
    n = len(y)
    if n <= 1:
        return 0.0

    differences = [y[i + 1] - y[i] for i in range(n - 1)]
    volatility_index = sum(abs(diff) for diff in differences) / (n - 1)
    return volatility_index


def trendline(data, lowest_price, buy_date):
    slope = calculate_slope(data)
    volatility_index = calculate_volatility_index(data)
    volatility_threshold = 25
    if lowest_price == data[0]:
        trend_dir = "asc"
    elif volatility_index > volatility_threshold:
        trend_dir = "flat"
    elif slope <= 0:
        trend_dir = "desc"
    else:
        trend_dir = "asc"

    if trend_dir == 'asc' and buy_date != date.today():
        trend_dir = "desc"

    logger.info(f"slope: {slope}, volatility_index: {volatility_index}, trend_dir: {trend_dir}")
    return trend_dir

score_levels = ["high", "low", "risky"]
airline_choices = ["emirates", "qatar", "united", "virgin", "frontier", "eastern"]
cabin_classes = ["economy", "business", "first", "economy_plus"]

def stops_list_func(min_stops, max_stops):
    integer_array = []
    if min_stops == max_stops:
        integer_array.append(max_stops)
    elif min_stops!= None and max_stops == None:
        for stop in range(min_stops, 4):
            integer_array.append(stop)
    elif min_stops == None and max_stops != None:
        for stop in range(0, max_stops+1):
            integer_array.append(stop)
    else:
        for stop in range(min_stops, max_stops+1):
            integer_array.append(stop)
    return integer_array

def fill_missing_dtds(sort_data, diff):
    """
    Fill missing outboundDTD points up to `diff` days using the nearest available values.
    Prefers the next (smaller) DTD if available; otherwise uses the previous (larger) one.
    """
    if not sort_data:
        return []

    # Build lookup for quick access
    dtd_map = {entry["outboundDTD"]: entry for entry in sort_data}
    available_dtds = sorted(dtd_map.keys())

    filled_data = []
    for dtd in range(diff, -1, -1):  # from diff down to 0
        if dtd in dtd_map:
            filled_data.append(dtd_map[dtd])
        else:
            # Try to find next (smaller DTD)
            next_dtd = next((x for x in range(dtd - 1, -1, -1) if x in dtd_map), None)
            # If not found, find previous (larger DTD)
            prev_dtd = next((x for x in range(dtd + 1, diff + 1) if x in dtd_map), None)

            if next_dtd is not None:
                fill_source = dtd_map[next_dtd]
            elif prev_dtd is not None:
                fill_source = dtd_map[prev_dtd]
            else:
                # fallback: first available record
                fill_source = dtd_map[available_dtds[0]]

            new_entry = fill_source.copy()
            new_entry["outboundDTD"] = dtd
            filled_data.append(new_entry)

    # Sort descending by DTD
    filled_data.sort(key=lambda x: x["outboundDTD"], reverse=True)
    return filled_data


def get_query(db: Session, agg_level, origin, destination, departure_date, search_class, airline, min_stops, max_stops):
    selected_columns = [
        # sqlalchemy.sql.expression.bindparam("updated_at", date.today()), 
        InfarePrice.search_class.label("cabin"),
        sqlalchemy.sql.expression.bindparam("agg_level", agg_level),
        InfarePrice.currency, 
        InfarePrice.outbound_DTD,
        # func.max(InfarePrice.observation_date).label("updated_at"),
        func.max(InfarePrice.price_max).label("prediction_max"), 
        func.min(InfarePrice.price_avg).label("prediction_avg"), 
        func.avg(InfarePrice.price_min).label("prediction_min")
    ]

    if agg_level == "airline":
        selected_columns.append(
            InfarePrice.carrier.label("airline")	
        )
    else:
        selected_columns.append(
            sqlalchemy.sql.expression.bindparam("airline", None), 
        )

    query = db.query( *selected_columns).filter( 
            InfarePrice.origin == origin,
            InfarePrice.destination == destination,
            InfarePrice.outbound_departure_date == departure_date,
            InfarePrice.currency == "USD",
        )

    query = query.filter(InfarePrice.search_class.in_(search_class))

    if airline:
        query = query.filter(InfarePrice.carrier.in_(airline)) 

    if min_stops != None or max_stops != None:
        integer_array = stops_list_func(min_stops, max_stops)
        query = query.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))

    if agg_level == "airline":
        query = query.group_by(InfarePrice.carrier)

    query = query.group_by(InfarePrice.search_class)
    # query = query.group_by(InfarePrice.currency)
    query = query.group_by(InfarePrice.outbound_DTD)
    return query

def aggregate_func(db, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops):
    selected_columns = [
            InfarePrice.carrier.label("airline")
            ]

    query1 = db.query( *selected_columns).filter( 
            InfarePrice.origin == origin,  
            InfarePrice.destination == destination,
            InfarePrice.outbound_departure_date == departure_date,
            InfarePrice.currency == "USD",
            InfarePrice.is_one_way == 1,
        )

    query1 = query1.filter(InfarePrice.search_class.in_(search_class))

    if airline:
        query1 = query1.filter(InfarePrice.carrier.in_(airline)) 

    if min_stops != None or max_stops != None:
        integer_array = stops_list_func(min_stops, max_stops)
        query1 = query1.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))
    
    query1 = query1.group_by(InfarePrice.search_class)
    # query1 = query1.group_by(InfarePrice.currency)
    
    # if agg_level == "airline":
    query1 = query1.group_by(InfarePrice.carrier)

    query2 = db.query( *selected_columns).filter( 
            InfarePrice.origin == destination,  
            InfarePrice.destination == origin,
            InfarePrice.outbound_departure_date == return_date,
            InfarePrice.currency == "USD",
            InfarePrice.is_one_way == 1,
        )

    query2 = query2.filter(InfarePrice.search_class.in_(search_class))

    if airline:
        query2 = query2.filter(InfarePrice.carrier.in_(airline)) 

    if min_stops != None or max_stops != None:
        integer_array = stops_list_func(min_stops, max_stops)
        query2 = query2.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))
    
    query2 = query2.group_by(InfarePrice.search_class)
    # query2 = query2.group_by(InfarePrice.currency)
    
    # if agg_level == "airline":
    query2 = query2.group_by(InfarePrice.carrier)

    u = union_all(query1,query2)

    aggregated_columns = [u.c.airline.label("airline")]

    result = db.query( *aggregated_columns).select_from(u)

    return result

def _get_candidate_region_origins(origin, destination):
    region_name = ORIGIN_TO_REGION_CONFIG.get(origin)
    if not region_name:
        return []
    origins = REGION_TO_ORIGINS_CONFIG.get(region_name)
    if not origins:
        return []
    return [o for o in origins if o != origin and o != destination]


def _get_candidate_region_destinations(origin, destination):
    """
    Fetch destinations in the same region as the requested destination, keeping origin fixed.
    Filters to OD pairs present in ORIGIN_DESTINATIONS_CONFIG for the requested cabin and
    respecting user-provided carriers (requires intersection when provided).
    """
    dest_region = ORIGIN_TO_REGION_CONFIG.get(destination)
    if not dest_region:
        return []
    destinations = REGION_TO_ORIGINS_CONFIG.get(dest_region)
    if not destinations:
        return []
    return [d for d in destinations if d != destination and d != origin]


def _get_region_model_coefficients(db, candidate_origins, candidate_destinations, requested_version, search_class, airline_list, is_one_way):
    """
    Shared region-based coefficient fetch for trend and availability paths.
    Batches retrieval across all candidate origins and destinations, applies one-way/round-trip fallbacks,
    then averages and synthesizes missing airlines.
    """
    region_coeff_data = []
    region_airlines = set()
    cabin = search_class[0] if search_class else None

    origins_with_carriers = set()
    destinations_with_carriers = set()
    for candidate_origin in candidate_origins:
        for candidate_destination in candidate_destinations:
            carriers = []
            if cabin:
                carriers = ORIGIN_DESTINATIONS_CONFIG.get(f"{candidate_origin}_{candidate_destination}", {}).get("carriers", {}).get(cabin, [])
            if not carriers:
                continue
            carriers = sorted(carriers)
            region_airlines.update(carriers)
            origins_with_carriers.add(candidate_origin)
            destinations_with_carriers.add(candidate_destination)

    if not origins_with_carriers or not destinations_with_carriers:
        return [], []

    carrier_filter = sorted(region_airlines)
    if airline_list:
        carrier_filter = sorted(set(carrier_filter) | set(airline_list))

    _, candidate_coeff = _fetch_region_versions_and_coeffs(
        db=db,
        origins=sorted(origins_with_carriers),
        destinations=sorted(destinations_with_carriers),
        airline_list=carrier_filter,
        search_class=search_class,
        is_one_way=is_one_way,
        requested_version=requested_version,
    )

    if not candidate_coeff and is_one_way == 0:
        # Try to synthesize round-trip from two one-ways (batched)
        _, forward_one_way = _fetch_region_versions_and_coeffs(
            db=db,
            origins=sorted(origins_with_carriers),
            destinations=sorted(destinations_with_carriers),
            airline_list=carrier_filter,
            search_class=search_class,
            is_one_way=1,
            requested_version=requested_version,
        )
        _, reverse_one_way = _fetch_region_versions_and_coeffs(
            db=db,
            origins=sorted(destinations_with_carriers),
            destinations=sorted(origins_with_carriers),
            airline_list=carrier_filter,
            search_class=search_class,
            is_one_way=1,
            requested_version=requested_version,
        )
        if forward_one_way and reverse_one_way:
            rev_lookup = {}
            for entry in reverse_one_way:
                rev_lookup[entry[:5]] = entry[5:]

            combined = []
            for entry_1 in forward_one_way:
                rev_tail = rev_lookup.get(entry_1[:5])
                if rev_tail:
                    combined.append(entry_1[:5] + tuple(x + y for x, y in zip(entry_1[5:], rev_tail)))
            candidate_coeff = combined
    if not candidate_coeff and is_one_way == 1:
        # Use round-trip coeffs halved to approximate one-way (batched)
        _, round_trip = _fetch_region_versions_and_coeffs(
            db=db,
            origins=sorted(origins_with_carriers),
            destinations=sorted(destinations_with_carriers),
            airline_list=carrier_filter,
            search_class=search_class,
            is_one_way=0,
            requested_version=requested_version,
        )
        if round_trip:
            divided = []
            for item in round_trip:
                divided_values = tuple(round((item[i] / 2), 6) if i >= 5 else item[i] for i in range(len(item)))
                divided.append(divided_values)
            candidate_coeff = divided

    if candidate_coeff:
        region_coeff_data.extend(candidate_coeff)

    if not region_coeff_data:
        return [], []

    # Average coefficients per (cabin, airline, currency, meta, key)
    averaged = []
    grouped = {}
    counts = {}
    base_grouped = {}
    base_counts = {}
    for row in region_coeff_data:
        # First 5 fields define the logical key used elsewhere in trend logic
        key = row[:5]
        values = row[5:]
        if key not in grouped:
            grouped[key] = [0.0] * len(values)
            counts[key] = 0
        for idx, val in enumerate(values):
            grouped[key][idx] += val
        counts[key] += 1

        base_key = (row[0], row[2], row[3], row[4])
        if base_key not in base_grouped:
            base_grouped[base_key] = [0.0] * len(values)
            base_counts[base_key] = 0
        for idx, val in enumerate(values):
            base_grouped[base_key][idx] += val
        base_counts[base_key] += 1

    for key, sums in grouped.items():
        count = counts[key]
        avg_values = tuple(round(v / count, 6) for v in sums)
        averaged.append(key + avg_values)

    base_average = {}
    for base_key, sums in base_grouped.items():
        count = base_counts[base_key]
        base_average[base_key] = tuple(round(v / count, 6) for v in sums)

    desired_airlines = set(region_airlines)
    if airline_list:
        desired_airlines.update(airline_list)

    existing_airlines = {row[1] for row in averaged}
    missing_airlines = sorted(desired_airlines - existing_airlines)

    for airline in missing_airlines:
        for base_key, avg_values in base_average.items():
            synthetic_row = (base_key[0], airline, base_key[1], base_key[2], base_key[3]) + avg_values
            averaged.append(synthetic_row)

    desired_airlines.update(missing_airlines)

    return averaged, sorted(desired_airlines)


def _fetch_region_versions_and_coeffs(
    db,
    origins,
    destinations,
    airline_list,
    search_class,
    is_one_way,
    requested_version,
):
    """
    Batched version of _fetch_versions_and_coeffs for multiple origins (and optional multiple destinations).
    """
    # Guard against dict mistakenly passed as requested_version
    if isinstance(requested_version, dict):
        requested_version = None
    if not airline_list or not origins or not destinations:
        return ({} if requested_version in (None, -1) else None), []

    base_filters = [
        ModelCoeff.origin.in_(origins),
        ModelCoeff.destination.in_(destinations),
        ModelCoeff.search_class.in_(search_class),
        ModelCoeff.is_deleted == False,
        ModelCoeff.is_one_way == is_one_way,
        ModelCoeff.carrier.in_(airline_list),
    ]

    base = (
        db.query(
            ModelCoeff.search_class.label("searchClass"),
            ModelCoeff.carrier.label("airline"),
            ModelCoeff.currency.label("currency"),
            ModelCoeff.version.label("version"),
            ModelCoeff.type.label("type"),
            ModelCoeff.Intercept.label("Intercept"),
            ModelCoeff.coefDate.label("coefDate"),
            ModelCoeff.coefDOW.label("coefDOW"),
            ModelCoeff.coefDTD.label("coefDTD"),
            ModelCoeff.v_season_1.label("v_season_1"),
            ModelCoeff.v_season_2.label("v_season_2"),
            ModelCoeff.v_season_3.label("v_season_3"),
            ModelCoeff.v_season_4.label("v_season_4"),
            ModelCoeff.v_season_5.label("v_season_5"),
            ModelCoeff.dep_sin_1.label("dep_sin_1"),
            ModelCoeff.dep_sin_2.label("dep_sin_2"),
            ModelCoeff.dep_sin_3.label("dep_sin_3"),
            ModelCoeff.dep_sin_4.label("dep_sin_4"),
            ModelCoeff.dep_sin_5.label("dep_sin_5"),
            ModelCoeff.dep_sin_6.label("dep_sin_6"),
            ModelCoeff.dep_sin_7.label("dep_sin_7"),
            ModelCoeff.dep_sin_8.label("dep_sin_8"),
            ModelCoeff.dep_sin_9.label("dep_sin_9"),
            ModelCoeff.dep_sin_10.label("dep_sin_10"),
            ModelCoeff.dep_sin_11.label("dep_sin_11"),
            ModelCoeff.dep_sin_12.label("dep_sin_12"),
            ModelCoeff.dep_sin_13.label("dep_sin_13"),
            ModelCoeff.dep_sin_14.label("dep_sin_14"),
            ModelCoeff.dep_sin_15.label("dep_sin_15"),
            ModelCoeff.dep_cos_1.label("dep_cos_1"),
            ModelCoeff.dep_cos_2.label("dep_cos_2"),
            ModelCoeff.dep_cos_3.label("dep_cos_3"),
            ModelCoeff.dep_cos_4.label("dep_cos_4"),
            ModelCoeff.dep_cos_5.label("dep_cos_5"),
            ModelCoeff.dep_cos_6.label("dep_cos_6"),
            ModelCoeff.dep_cos_7.label("dep_cos_7"),
            ModelCoeff.dep_cos_8.label("dep_cos_8"),
            ModelCoeff.dep_cos_9.label("dep_cos_9"),
            ModelCoeff.dep_cos_10.label("dep_cos_10"),
            ModelCoeff.dep_cos_11.label("dep_cos_11"),
            ModelCoeff.dep_cos_12.label("dep_cos_12"),
            ModelCoeff.dep_cos_13.label("dep_cos_13"),
            ModelCoeff.dep_cos_14.label("dep_cos_14"),
            ModelCoeff.dep_cos_15.label("dep_cos_15"),
            ModelCoeff.dtd_sin_1.label("dtd_sin_1"),
            ModelCoeff.dtd_sin_2.label("dtd_sin_2"),
            ModelCoeff.dtd_sin_3.label("dtd_sin_3"),
            ModelCoeff.dtd_sin_4.label("dtd_sin_4"),
            ModelCoeff.dtd_sin_5.label("dtd_sin_5"),
            ModelCoeff.dtd_sin_6.label("dtd_sin_6"),
            ModelCoeff.dtd_sin_7.label("dtd_sin_7"),
            ModelCoeff.dtd_sin_8.label("dtd_sin_8"),
            ModelCoeff.dtd_sin_9.label("dtd_sin_9"),
            ModelCoeff.dtd_sin_10.label("dtd_sin_10"),
            ModelCoeff.dtd_sin_11.label("dtd_sin_11"),
            ModelCoeff.dtd_sin_12.label("dtd_sin_12"),
            ModelCoeff.dtd_sin_13.label("dtd_sin_13"),
            ModelCoeff.dtd_sin_14.label("dtd_sin_14"),
            ModelCoeff.dtd_sin_15.label("dtd_sin_15"),
            ModelCoeff.dtd_cos_1.label("dtd_cos_1"),
            ModelCoeff.dtd_cos_2.label("dtd_cos_2"),
            ModelCoeff.dtd_cos_3.label("dtd_cos_3"),
            ModelCoeff.dtd_cos_4.label("dtd_cos_4"),
            ModelCoeff.dtd_cos_5.label("dtd_cos_5"),
            ModelCoeff.dtd_cos_6.label("dtd_cos_6"),
            ModelCoeff.dtd_cos_7.label("dtd_cos_7"),
            ModelCoeff.dtd_cos_8.label("dtd_cos_8"),
            ModelCoeff.dtd_cos_9.label("dtd_cos_9"),
            ModelCoeff.dtd_cos_10.label("dtd_cos_10"),
            ModelCoeff.dtd_cos_11.label("dtd_cos_11"),
            ModelCoeff.dtd_cos_12.label("dtd_cos_12"),
            ModelCoeff.dtd_cos_13.label("dtd_cos_13"),
            ModelCoeff.dtd_cos_14.label("dtd_cos_14"),
            ModelCoeff.dtd_cos_15.label("dtd_cos_15"),
            func.max(ModelCoeff.version).over(partition_by=[ModelCoeff.origin, ModelCoeff.destination, ModelCoeff.carrier, ModelCoeff.is_one_way]).label("max_version_per_origin_carrier"),
        )
        .filter(*base_filters)
    ).subquery()

    select_cols = [
        base.c.searchClass, base.c.airline, base.c.currency, base.c.version, base.c.type,
        base.c.Intercept, base.c.coefDate, base.c.coefDOW, base.c.coefDTD,
        base.c.v_season_1, base.c.v_season_2, base.c.v_season_3, base.c.v_season_4, base.c.v_season_5,
        base.c.dep_sin_1, base.c.dep_sin_2, base.c.dep_sin_3, base.c.dep_sin_4, base.c.dep_sin_5,
        base.c.dep_sin_6, base.c.dep_sin_7, base.c.dep_sin_8, base.c.dep_sin_9, base.c.dep_sin_10,
        base.c.dep_sin_11, base.c.dep_sin_12, base.c.dep_sin_13, base.c.dep_sin_14, base.c.dep_sin_15,
        base.c.dep_cos_1, base.c.dep_cos_2, base.c.dep_cos_3, base.c.dep_cos_4, base.c.dep_cos_5,
        base.c.dep_cos_6, base.c.dep_cos_7, base.c.dep_cos_8, base.c.dep_cos_9, base.c.dep_cos_10,
        base.c.dep_cos_11, base.c.dep_cos_12, base.c.dep_cos_13, base.c.dep_cos_14, base.c.dep_cos_15,
        base.c.dtd_sin_1, base.c.dtd_sin_2, base.c.dtd_sin_3, base.c.dtd_sin_4, base.c.dtd_sin_5,
        base.c.dtd_sin_6, base.c.dtd_sin_7, base.c.dtd_sin_8, base.c.dtd_sin_9, base.c.dtd_sin_10,
        base.c.dtd_sin_11, base.c.dtd_sin_12, base.c.dtd_sin_13, base.c.dtd_sin_14, base.c.dtd_sin_15,
        base.c.dtd_cos_1, base.c.dtd_cos_2, base.c.dtd_cos_3, base.c.dtd_cos_4, base.c.dtd_cos_5,
        base.c.dtd_cos_6, base.c.dtd_cos_7, base.c.dtd_cos_8, base.c.dtd_cos_9, base.c.dtd_cos_10,
        base.c.dtd_cos_11, base.c.dtd_cos_12, base.c.dtd_cos_13, base.c.dtd_cos_14, base.c.dtd_cos_15,
        base.c.max_version_per_origin_carrier,
    ]

    query = db.query(*select_cols).select_from(base)

    if requested_version in (None, -1):
        query = query.filter(base.c.version == base.c.max_version_per_origin_carrier)
        version_value = {}
    else:
        target_version = case(
            (requested_version <= base.c.max_version_per_origin_carrier, requested_version),
            else_=base.c.max_version_per_origin_carrier,
        )
        query = query.filter(base.c.version == target_version)
        version_value = {}

    rows = query.all()
    cleaned_rows = []

    if requested_version in (None, -1):
        for row in rows:
            key = (row.searchClass, row.airline)
            if key not in version_value:
                version_value[key] = row.version
            cleaned_rows.append(tuple(row)[:-1])  # drop helper column
    else:
        for row in rows:
            key = (row.searchClass, row.airline)
            version_value[key] = min(requested_version, row.max_version_per_origin_carrier)
            cleaned_rows.append(tuple(row)[:-1])  # drop helper column

    return version_value, cleaned_rows

def _airline_has_valid_predictions(carrier_coeffs, d1, d2, diff, seasonal, stop_event, cabin, is_one_way):
    """
    Check if a carrier yields valid predictions (non-inf, non-integer) for any DTD.
    Stops early if stop_event is set.
    """
    if stop_event.is_set() or not carrier_coeffs:
        return False

    coeff_lookup = {}
    for item in carrier_coeffs:
        coeff_lookup[item[4]] = item[5:]

    count = 0
    for i in range(diff + 1):
        if stop_event.is_set():
            break
        all_prices = data_scoring(d2, d1 + timedelta(days=i), coeff_lookup, seasonal)
        if all_prices:
            if (
                all_prices["avg"] != float("inf")
                and not all_prices["avg"].is_integer()
                and all_prices["min"] != float("inf")
                and not all_prices["min"].is_integer()
                and all_prices["max"] != float("inf")
                and not all_prices["max"].is_integer()
                and _is_within_outlier_bounds(all_prices["min"], cabin, is_one_way)
                and _is_within_outlier_bounds(all_prices["avg"], cabin, is_one_way)
                and _is_within_outlier_bounds(all_prices["max"], cabin, is_one_way)
            ):
                count+=1
        remaining = diff - i
        threshold = diff if diff <= 5 else diff * 0.85
        if count + remaining < threshold:
            break
    if diff > 5:
        return True if count >= diff*0.85 else False
    else:
        return True if count == diff else False

def build_availability_airline_list_based_on_coefficients(model_coeff_data, cabin, airline_list, d1, d2, diff, seasonal, departure_date, db, is_one_way):
    model_coeff_data = get_unique_model_coeff_data(model_coeff_data)
    # Parallel/early-exit path (applies to all DTDs)
    stop_event = threading.Event()
    carrier_coeff_map = {
        carrier: [item for item in model_coeff_data if item[0] == cabin and item[1] == carrier]
        for carrier in airline_list
    }
    futures = {
        availability_executor.submit(
            _airline_has_valid_predictions,
            carrier_coeffs,
            d1,
            d2,
            diff,
            seasonal,
            stop_event,
            cabin,
            is_one_way,
        ): carrier
        for carrier, carrier_coeffs in carrier_coeff_map.items()
        if carrier_coeffs
    }
    for future in as_completed(futures):
        try:
            if future.result():
                stop_event.set()
                return airline_list
        except Exception as exc:
            logger.error(f"Error while validating carrier availability: {exc}")
    return []

def _build_trend_data_for_coefficients(data, model_coeff_data, result, cabin, airline_list, d1, d2, diff, seasonal, departure_date, include_summary, db, is_one_way):
    currency_data = db.query(ScCurrencyLookup.currency_exchange_rates).order_by(ScCurrencyLookup.created_at.desc()).first()
    currency_data = json.loads(currency_data[0])
    model_coeff_data = get_unique_model_coeff_data(model_coeff_data)
    available_airlines = set()
    lookup = {}
    average_trend_data = []
    airline_names = [item['airline'] for item in result['items'][cabin] if item['aggregate'] == 'airline' and item['airline'] != None]
    for carrier in airline_list:
        if cabin in lookup and carrier in lookup[cabin]:
            pass
        else:
            items = [item for item in model_coeff_data if item[0] == cabin and item[1] == carrier]
            for item in items:
                lookup[item[4]] = item[5:]
            if not items:
                continue
            coeff_currency = item[2]
        all_prices = {}
        min_prices = []
        summaryData = []
        sort_data = []
        calculateAdjustmentRatio = True
        latest_price_data = [item for item in result["items"][cabin] if item['airline'] == carrier and item['searchClass'] == cabin]
        if latest_price_data:
            latest_price = latest_price_data[0]
        else:
            latest_price = []
        logger.info(f"latest price {latest_price}")
        if latest_price:
            currency_factor = 1
            currency_value = currency_data.get(coeff_currency, "")
            if currency_value:
                currency_factor = currency_value
            twai_low = latest_price.get("low")
            lower_cap = None
            upper_cap = None
            if twai_low not in (None, 0):
                lower_cap = twai_low * 0.2
                upper_cap = twai_low * 1.8
            for i in range(diff + 1):
                all_prices = data_scoring(d2, d1 + timedelta(days=i), lookup, seasonal)
                if all_prices:
                    # Existing numeric/infinite checks, plus outlier bounds.
                    if (
                        all_prices["avg"] != float("inf")
                        and not all_prices["avg"].is_integer()
                        and all_prices["min"] != float("inf")
                        and not all_prices["min"].is_integer()
                        and all_prices["max"] != float("inf")
                        and not all_prices["max"].is_integer()
                        and _is_within_outlier_bounds(all_prices["min"], cabin, is_one_way)
                        and _is_within_outlier_bounds(all_prices["avg"], cabin, is_one_way)
                        and _is_within_outlier_bounds(all_prices["max"], cabin, is_one_way)
                    ):
                        available_airlines.add(carrier)
                        if calculateAdjustmentRatio:
                            adjusted_price_ratio = {
                                "minRatio": latest_price["low"] / (all_prices['min'] / currency_factor),
                                "avgRatio": latest_price["median"] / (all_prices['avg'] / currency_factor),
                                "maxRatio": latest_price["high"] / (all_prices['max'] / currency_factor),
                            }
                            calculateAdjustmentRatio = False
                        raw_min = adjusted_price_ratio["minRatio"] * (all_prices['min'] / currency_factor)
                        raw_avg = adjusted_price_ratio["avgRatio"] * (all_prices['avg'] / currency_factor)
                        raw_max = adjusted_price_ratio["maxRatio"] * (all_prices['max'] / currency_factor)
                        norm_min, norm_avg, norm_max = _normalize_pred_triplet(raw_min, raw_avg, raw_max)
                        if lower_cap is not None and upper_cap is not None:
                            norm_min = min(max(norm_min, lower_cap), upper_cap)
                            norm_avg = min(max(norm_avg, lower_cap), upper_cap)
                            norm_max = min(max(norm_max, lower_cap), upper_cap)
                        min_prices.append(norm_min)
                        sort_data.append({
                            "outboundDTD": diff - i,
                            "predictionMin": norm_min,
                            "predictionAvg": norm_avg,
                            "predictionMax": norm_max,
                        })
            if len(min_prices) and len(sort_data):
                sort_data = fill_missing_dtds(sort_data, diff)
                # Ensure outboundDTD is ordered consistently (highest DTD first).
                sort_data.sort(key=lambda x: x["outboundDTD"], reverse=True)
                low_price = sys.maxsize
                lowest_price_date = None
                for price in range(len(sort_data)):
                    if sort_data[price]["predictionMin"] < low_price:
                        low_price = sort_data[price]["predictionMin"]
                        lowest_price_date = sort_data[price]["outboundDTD"]

                if lowest_price_date is None:
                    continue  # No valid entries after filtering; skip summary for this carrier.

                buy_date = departure_date - relativedelta(days=lowest_price_date)
                buy_days = (buy_date - date.today()).days
                diff_days = (departure_date - buy_date).days
                range_date_min = 0
                if buy_days <= 3:
                    range_date_min = 3 - buy_days
                elif diff_days <= 3:
                    range_date_min = diff_days - 3

                min_date = buy_date - relativedelta(days=(3 - range_date_min))
                max_date = buy_date + relativedelta(days=(3 + range_date_min))
                trend_dir = trendline(min_prices, low_price, buy_date)
                buy_date_range = {"minDate": min_date, "maxDate": max_date}
                min_confidence = 80
                max_confidence = 101
                if trend_dir == "flat":
                    min_confidence = 70
                    max_confidence = 86
                summaryData.append({"confidence": random.randrange(min_confidence, max_confidence), "trend": trend_dir, "lowestTrendPrice": low_price, "bookingRange": buy_date_range, "bookingDate": buy_date})
                data.append({"summary": summaryData, "data": sort_data, "updatedAt": date.today(), "currency": "USD", "searchClass": cabin, "airline": carrier, "aggregate": "airline"})

    airline_names_data = [item['airline'] for item in data if item['aggregate'] == 'airline' and item['airline'] != None and item['searchClass'] == cabin]
    if airline_names and airline_names_data:
        missing_airlines = list(set(airline_names) - set(airline_names_data))
    else:
        missing_airlines = []

    if data and missing_airlines:
        search_class_groups = defaultdict(list)
        for entry in data:
            search_class_groups[entry["searchClass"]].append(entry)

        for crew, entries in search_class_groups.items():
            grouped_data = defaultdict(lambda: {
                "predictionMin_total": 0.0,
                "predictionAvg_total": 0.0,
                "predictionMax_total": 0.0,
                "count": 0
            })

            for row in entries:
                for entry in row["data"]:
                    key = (crew, entry["outboundDTD"])
                    grouped_data[key]["predictionMin_total"] += entry["predictionMin"]
                    grouped_data[key]["predictionAvg_total"] += entry["predictionAvg"]
                    grouped_data[key]["predictionMax_total"] += entry["predictionMax"]
                    grouped_data[key]["count"] += 1

            average_trend_result = []
            for (crew_key, outbound_dtd), values in grouped_data.items():
                count = values["count"]
                avg_min = values["predictionMin_total"] / count
                avg_avg = values["predictionAvg_total"] / count
                avg_max = values["predictionMax_total"] / count

                average_trend_result.append({
                    "avg_outboundDTD": outbound_dtd,
                    "avg_predictionMin": avg_min,
                    "avg_predictionAvg": avg_avg,
                    "avg_predictionMax": avg_max
                })

            average_trend_data.append({"average_trend_result": average_trend_result, "searchClass": crew})

        if average_trend_data:
            for missing_airline in missing_airlines:
                latest_price_data_2 = [item for item in result["items"][cabin] if item.get('airline') == missing_airline and item.get('searchClass') == cabin]
                if latest_price_data_2:
                    latest_price_2 = latest_price_data_2[0]
                else:
                    latest_price_2 = []
                logger.info(f"latest price missing {latest_price_2}")
                min_prices_missing = []
                sort_data_missing = []
                summaryData_miising = []
                calculateAdjustmentRatio_2 = True
                base = average_trend_data[0]
                if latest_price_2:
                    twai_low_2 = latest_price_2.get("low")
                    lower_cap_2 = None
                    upper_cap_2 = None
                    if twai_low_2 not in (None, 0):
                        lower_cap_2 = twai_low_2 * 0.2
                        upper_cap_2 = twai_low_2 * 1.8
                    for base_data in base["average_trend_result"]:
                        if base_data["avg_outboundDTD"] == diff and calculateAdjustmentRatio_2:
                            adjusted_price_ratio = {
                                "minRatio": latest_price_2["low"] / (base_data['avg_predictionMin']),
                                "avgRatio": latest_price_2["median"] / (base_data['avg_predictionAvg']),
                                "maxRatio": latest_price_2["high"] / (base_data['avg_predictionMax']),
                            }
                            calculateAdjustmentRatio_2 = False
                        raw_min = adjusted_price_ratio["minRatio"] * base_data['avg_predictionMin']
                        raw_avg = adjusted_price_ratio["avgRatio"] * base_data['avg_predictionAvg']
                        raw_max = adjusted_price_ratio["maxRatio"] * base_data['avg_predictionMax']
                        norm_min, norm_avg, norm_max = _normalize_pred_triplet(raw_min, raw_avg, raw_max)
                        if lower_cap_2 is not None and upper_cap_2 is not None:
                            norm_min = min(max(norm_min, lower_cap_2), upper_cap_2)
                            norm_avg = min(max(norm_avg, lower_cap_2), upper_cap_2)
                            norm_max = min(max(norm_max, lower_cap_2), upper_cap_2)
                        min_prices_missing.append(norm_min)
                        sort_data_missing.append({
                            "outboundDTD": base_data["avg_outboundDTD"],
                            "predictionMin": norm_min,
                            "predictionAvg": norm_avg,
                            "predictionMax": norm_max,
                        })

                if len(min_prices_missing) and len(sort_data_missing):
                    # Order synthesized carrier series from highest DTD to 0 for consistency.
                    sort_data_missing.sort(key=lambda x: x["outboundDTD"], reverse=True)
                    low_price = sys.maxsize
                    lowest_price_date = None
                    for price in range(len(sort_data_missing)):
                        if sort_data_missing[price]["predictionMin"] < low_price:
                            low_price = sort_data_missing[price]["predictionMin"]
                            lowest_price_date = sort_data_missing[price]["outboundDTD"]

                    if lowest_price_date is None:
                        continue  # No valid entries; skip synthesized carrier summary.

                    buy_date = departure_date - relativedelta(days=lowest_price_date)
                    buy_days = (buy_date - date.today()).days
                    diff_days = (departure_date - buy_date).days
                    range_date_min = 0
                    if buy_days <= 3:
                        range_date_min = 3 - buy_days
                    elif diff_days <= 3:
                        range_date_min = diff_days - 3

                    min_date = buy_date - relativedelta(days=(3 - range_date_min))
                    max_date = buy_date + relativedelta(days=(3 + range_date_min))
                    trend_dir = trendline(min_prices_missing, low_price, buy_date)
                    buy_date_range = {"minDate": min_date, "maxDate": max_date}
                    min_confidence = 80
                    max_confidence = 101
                    if trend_dir == "flat":
                        min_confidence = 70
                        max_confidence = 86
                    summaryData_miising.append({"confidence": random.randrange(min_confidence, max_confidence), "trend": trend_dir, "lowestTrendPrice": low_price, "bookingRange": buy_date_range, "bookingDate": buy_date})
                    data.append({"summary": summaryData_miising, "data": sort_data_missing, "updatedAt": date.today(), "currency": "USD", "searchClass": cabin, "airline": missing_airline, "aggregate": "airline"})

    if data:
        lowest_entry = None
        lowest_price = float("inf")
        for item in data:
            if item and len(item["data"]) < (diff + 1):
                item["data"] = fill_missing_dtds(item["data"], diff)

            if include_summary:
                entry = next((d for d in item["data"] if d["outboundDTD"] == diff), None)
                if entry["predictionMin"] < lowest_price:
                    lowest_price = entry["predictionMin"]
                    lowest_entry = item.copy()

        if lowest_entry:
            market_entry = {
                'summary': list(lowest_entry['summary']),
                'data': list(lowest_entry['data']),
                'updatedAt': str(date.today()),
                'currency': lowest_entry['currency'],
                'searchClass': lowest_entry['searchClass'],
                'airline': None,
                'aggregate': 'market'
            }

            data.append(market_entry)

    return data

def _twai_response_in_background(
    origin,
    destination,
    departure_date,
    return_date,
    cabin,
    airline_list,
    non_stop,
    agg_level,
    run_twai=True,
    availability_payload=None,
    search_id=None,
    user_id=None,
    app_name=None,
):
    if not SessionLocal:
        logger.error("Background sc_twai_response failed. SessionLocal is not available.")
        return

    logger.info("Background tasks for availability started")
    db_bg: Session = SessionLocal()

    try:
        if availability_payload and search_id is not None:
            response_to_save = scfiTrendAvailabilityResponse(
                response=availability_payload,
                created_at=datetime.now(),
                user_id=user_id,
                search_id=search_id,
                app=app_name,
            )
            db_bg.add(response_to_save)
            db_bg.commit()
            logger.info("Background availability response persisted")

        if run_twai:
            sc_twai_response(
                db=db_bg,
                origin=origin,
                destination=destination,
                departure_date=departure_date,
                return_date=return_date,
                cabin=cabin,
                airline_list=airline_list,
                non_stop=non_stop,
                agg_level=agg_level,
            )
            logger.info("Background sc_twai_response finished")
    except Exception as e:
        logger.exception(f"Background availability tasks failed: {e}")
        db_bg.rollback()
    finally:
        db_bg.close()

def trend_availability_response(origin, destination, departure_date, model_version_req, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, request, params, user_id):
    # logger.info(f"Initial entry with departure date={departure_date} and inital time={datetime.now()}")
    search_class = [ cabin.value if type(cabin) != str else cabin for cabin in cabins ][:1]

    is_one_way = 1 
    if return_date:
        is_one_way = 0

    app_name = get_app_name(request)
    if airline_list is None or airline_list == []:
        key = search_class[0] if search_class else None
        if key:
            airline_list = ORIGIN_DESTINATIONS_CONFIG.get(f"{origin}_{destination}", {}).get("carriers", {}).get(key, [])
        else:
            airline_list = []
    # logger.info(f"Before search_id creation {datetime.now()}")

    search_id_future = None
    search_id = None

    if SessionLocal:
        def _compute_search_id():
            session = SessionLocal()
            try:
                return get_search_id(
                    origin,
                    destination,
                    departure_date,
                    model_version_req,
                    return_date,
                    search_class,
                    agg_level,
                    airline_list,
                    include_summary,
                    min_stops,
                    max_stops,
                    locale,
                    session,
                    params,
                    user_id,
                    app_name,
                )
            finally:
                session.close()

        executor = ThreadPoolExecutor(max_workers=1)
        search_id_future = executor.submit(_compute_search_id)
    else:
        search_id = get_search_id(origin, destination, departure_date, model_version_req, return_date, search_class, agg_level, airline_list, include_summary, min_stops, max_stops, locale, db, params, user_id, app_name) 
    # logger.info(f"After search_id running in the background {datetime.now()}")
    
    d1 = date.today()
    d2 = departure_date
    diff = (d2 - d1).days
    seasonal = [0,0,0,0,0]
    response_airline_list = []
    season_column = [SeasonDefinition.idseason.label("idseason")]
    query_season = db.query( *season_column).filter(
    SeasonDefinition.departuredate == str(departure_date),
    )

    query_season =query_season.first()
    seasonal[int(query_season[0][0])-1] = 1
    cabin = search_class[0]
    if agg_level=="airline" and airline_list:
        # logger.info(f"Fetching model coefficients for availability at {datetime.now()}")
        model_version, model_coeff_data = _fetch_versions_and_coeffs(db, origin, destination, airline_list, search_class, is_one_way, model_version_req)

        if not model_coeff_data and is_one_way == 0:
            _, model_coeff_result_1 = _fetch_versions_and_coeffs(db, origin, destination, airline_list, search_class, 1, model_version_req)
            if model_coeff_result_1:
                _, model_coeff_result_2 = _fetch_versions_and_coeffs(db, destination, origin, airline_list, search_class, 1, model_version_req)
                if model_coeff_result_2:
                    model_coeff_data = []
                    for entry_1 in model_coeff_result_1:
                        for entry_2 in model_coeff_result_2:
                            if entry_1[:5] == entry_2[:5]:
                                new_entry = entry_1[:5] + tuple(x + y for x, y in zip(entry_1[5:], entry_2[5:]))
                                model_coeff_data.append(new_entry)
                                break

        if not model_coeff_data and is_one_way == 1:
            _, model_coeff_result = _fetch_versions_and_coeffs(db, origin, destination, airline_list, search_class, 0, model_version_req)
            model_coeff_data = []
            for item in model_coeff_result:
                divided_values = tuple(round((item[i] / 2), 6) if i >= 5 else item[i] for i in range(len(item)))
                model_coeff_data.append(divided_values)
        

        if model_coeff_data:
            # logger.info(f"Building availability airline list based on coefficients at {datetime.now()}")
            response_airline_list = build_availability_airline_list_based_on_coefficients(model_coeff_data, cabin, airline_list, d1, d2, diff, seasonal, departure_date, db, is_one_way)
            
    if agg_level=="airline" and not response_airline_list:
        # logger.info(f"No valid coefficients found for direct origin-destination. Attempting region-based retrieval at {datetime.now()}")
        candidate_origins = _get_candidate_region_origins(origin, destination)
        if candidate_origins:
            region_coeff_data, region_airline_list = _get_region_model_coefficients(db, candidate_origins, [destination], model_version_req, search_class, airline_list, is_one_way)
            if region_coeff_data:
                response_airline_list = build_availability_airline_list_based_on_coefficients(region_coeff_data, cabin, region_airline_list, d1, d2, diff, seasonal, departure_date, db, is_one_way)
                
    if agg_level=="airline" and not response_airline_list:
        candidate_destinations = _get_candidate_region_destinations(origin, destination)
        if candidate_destinations:
            region_coeff_data, region_airline_list = _get_region_model_coefficients(db, [origin], candidate_destinations, model_version_req, search_class, airline_list, is_one_way)
            if region_coeff_data:
                response_airline_list = build_availability_airline_list_based_on_coefficients(region_coeff_data, cabin, region_airline_list, d1, d2, diff, seasonal, departure_date, db, is_one_way)

    # logger.info(f"Before search_id retrieval for availability response {datetime.now()}")
    if search_id is None:
        if search_id_future:
            try:
                search_id = search_id_future.result()
            except Exception as e:
                logger.exception(f"Background search_id retrieval failed, falling back to synchronous fetch: {e}")
                search_id = get_search_id(origin, destination, departure_date, model_version_req, return_date, search_class, agg_level, airline_list, include_summary, min_stops, max_stops, locale, db, params, user_id, app_name)
            finally:
                try:
                    executor.shutdown(wait=False)
                except Exception:
                    executor.shutdown()
        else:
            search_id = get_search_id(origin, destination, departure_date, model_version_req, return_date, search_class, agg_level, airline_list, include_summary, min_stops, max_stops, locale, db, params, user_id, app_name)
    # logger.info(f"After search_id retrieval for availability response {datetime.now()}")
    is_intelligent_availability = False
    if response_airline_list:
        is_intelligent_availability = True
    response = {"isIntelligenceAvailable": is_intelligent_availability, "airlineList": response_airline_list, "searchId": search_id}
    # logger.info(f"Before dumping response to scfiTrendAvailibilityResponse table and twai background call {datetime.now()}")
    temp_serialized=json.dumps(response, default=str)
    if not SessionLocal:
        logger.warning("SessionLocal unavailable; persisting availability response synchronously")
        response_to_save=scfiTrendAvailabilityResponse(response=temp_serialized,created_at=datetime.now(),user_id=user_id,search_id=search_id, app=app_name)
        db.add(response_to_save)
        db.commit()
        if is_intelligent_availability:
            sc_twai_response(db=db, origin=origin, destination=destination, departure_date=departure_date, return_date=return_date, cabin=cabin, airline_list=airline_list, non_stop=True if (max_stops == 0 or min_stops == 0) else False, agg_level=agg_level)
        return response
    non_stop = True if (max_stops == 0 or min_stops == 0) else False
    bg_thread = threading.Thread(
        target=_twai_response_in_background,
        args=(
            origin,
            destination,
            departure_date,
            return_date,
            cabin,
            airline_list,
            non_stop,
            agg_level,
        ),
        kwargs={
            "run_twai": is_intelligent_availability,
            "availability_payload": temp_serialized,
            "search_id": search_id,
            "user_id": user_id,
            "app_name": app_name,
        },
        daemon=True,
    )
    bg_thread.start()
    # logger.info(f"+++ MAIN THREAD ({search_id}): Background availability save and twai (if enabled) started at {datetime.now()} +++")
    return response

def _fetch_versions_and_coeffs(db, origin, destination, airline_list, search_class, is_one_way, requested_version):
    """
    Single DB call that reproduces the combined behavior of:
      - model_version_logic_new + get_model_coefficients  (when requested_version is None/-1)
      - model_version_logic + get_model_coefficients_default (when requested_version is an int)

    Key compatibility points:
      1) is_one_way is included in the base filter BEFORE computing max(version) windows
         (fixes the OW/RT mixing bug).
      2) For latest-per-carrier mode, coeff rows are filtered by:
           version IN set(max_version_per_carrier values)
         (matches get_model_coefficients(dict) behavior; not the stricter per-carrier equality).
    """
    # Guard against dict mistakenly passed as requested_version
    if isinstance(requested_version, dict):
        requested_version = None
    if not airline_list:
        return ({} if requested_version in (None, -1) else None), []

    # Base filters MUST match the coefficient universe used by the old code
    # (including is_one_way, airline_list, is_deleted, search_class).
    base_filters = [
        ModelCoeff.origin == origin,
        ModelCoeff.destination == destination,
        ModelCoeff.search_class.in_(search_class),
        ModelCoeff.is_deleted == False,
    ]

    if requested_version in (None, -1):
        base_filters.append(ModelCoeff.carrier.in_(airline_list))
    # Mirror model_version_logic: when a single airline is passed with an explicit version,
    # cap the max computation to that carrier; otherwise, leave carriers unconstrained for max.
    if requested_version not in (None, -1) and len(airline_list) == 1:
        base_filters.append(ModelCoeff.carrier.in_(airline_list))

    base = (
        db.query(
            ModelCoeff.search_class.label("searchClass"),
            ModelCoeff.carrier.label("airline"),
            ModelCoeff.currency.label("currency"),
            ModelCoeff.version.label("version"),
            ModelCoeff.type.label("type"),
            ModelCoeff.is_one_way.label("is_one_way"),
            ModelCoeff.Intercept.label("Intercept"),
            ModelCoeff.coefDate.label("coefDate"),
            ModelCoeff.coefDOW.label("coefDOW"),
            ModelCoeff.coefDTD.label("coefDTD"),
            ModelCoeff.v_season_1.label("v_season_1"),
            ModelCoeff.v_season_2.label("v_season_2"),
            ModelCoeff.v_season_3.label("v_season_3"),
            ModelCoeff.v_season_4.label("v_season_4"),
            ModelCoeff.v_season_5.label("v_season_5"),
            ModelCoeff.dep_sin_1.label("dep_sin_1"),
            ModelCoeff.dep_sin_2.label("dep_sin_2"),
            ModelCoeff.dep_sin_3.label("dep_sin_3"),
            ModelCoeff.dep_sin_4.label("dep_sin_4"),
            ModelCoeff.dep_sin_5.label("dep_sin_5"),
            ModelCoeff.dep_sin_6.label("dep_sin_6"),
            ModelCoeff.dep_sin_7.label("dep_sin_7"),
            ModelCoeff.dep_sin_8.label("dep_sin_8"),
            ModelCoeff.dep_sin_9.label("dep_sin_9"),
            ModelCoeff.dep_sin_10.label("dep_sin_10"),
            ModelCoeff.dep_sin_11.label("dep_sin_11"),
            ModelCoeff.dep_sin_12.label("dep_sin_12"),
            ModelCoeff.dep_sin_13.label("dep_sin_13"),
            ModelCoeff.dep_sin_14.label("dep_sin_14"),
            ModelCoeff.dep_sin_15.label("dep_sin_15"),
            ModelCoeff.dep_cos_1.label("dep_cos_1"),
            ModelCoeff.dep_cos_2.label("dep_cos_2"),
            ModelCoeff.dep_cos_3.label("dep_cos_3"),
            ModelCoeff.dep_cos_4.label("dep_cos_4"),
            ModelCoeff.dep_cos_5.label("dep_cos_5"),
            ModelCoeff.dep_cos_6.label("dep_cos_6"),
            ModelCoeff.dep_cos_7.label("dep_cos_7"),
            ModelCoeff.dep_cos_8.label("dep_cos_8"),
            ModelCoeff.dep_cos_9.label("dep_cos_9"),
            ModelCoeff.dep_cos_10.label("dep_cos_10"),
            ModelCoeff.dep_cos_11.label("dep_cos_11"),
            ModelCoeff.dep_cos_12.label("dep_cos_12"),
            ModelCoeff.dep_cos_13.label("dep_cos_13"),
            ModelCoeff.dep_cos_14.label("dep_cos_14"),
            ModelCoeff.dep_cos_15.label("dep_cos_15"),
            ModelCoeff.dtd_sin_1.label("dtd_sin_1"),
            ModelCoeff.dtd_sin_2.label("dtd_sin_2"),
            ModelCoeff.dtd_sin_3.label("dtd_sin_3"),
            ModelCoeff.dtd_sin_4.label("dtd_sin_4"),
            ModelCoeff.dtd_sin_5.label("dtd_sin_5"),
            ModelCoeff.dtd_sin_6.label("dtd_sin_6"),
            ModelCoeff.dtd_sin_7.label("dtd_sin_7"),
            ModelCoeff.dtd_sin_8.label("dtd_sin_8"),
            ModelCoeff.dtd_sin_9.label("dtd_sin_9"),
            ModelCoeff.dtd_sin_10.label("dtd_sin_10"),
            ModelCoeff.dtd_sin_11.label("dtd_sin_11"),
            ModelCoeff.dtd_sin_12.label("dtd_sin_12"),
            ModelCoeff.dtd_sin_13.label("dtd_sin_13"),
            ModelCoeff.dtd_sin_14.label("dtd_sin_14"),
            ModelCoeff.dtd_sin_15.label("dtd_sin_15"),
            ModelCoeff.dtd_cos_1.label("dtd_cos_1"),
            ModelCoeff.dtd_cos_2.label("dtd_cos_2"),
            ModelCoeff.dtd_cos_3.label("dtd_cos_3"),
            ModelCoeff.dtd_cos_4.label("dtd_cos_4"),
            ModelCoeff.dtd_cos_5.label("dtd_cos_5"),
            ModelCoeff.dtd_cos_6.label("dtd_cos_6"),
            ModelCoeff.dtd_cos_7.label("dtd_cos_7"),
            ModelCoeff.dtd_cos_8.label("dtd_cos_8"),
            ModelCoeff.dtd_cos_9.label("dtd_cos_9"),
            ModelCoeff.dtd_cos_10.label("dtd_cos_10"),
            ModelCoeff.dtd_cos_11.label("dtd_cos_11"),
            ModelCoeff.dtd_cos_12.label("dtd_cos_12"),
            ModelCoeff.dtd_cos_13.label("dtd_cos_13"),
            ModelCoeff.dtd_cos_14.label("dtd_cos_14"),
            ModelCoeff.dtd_cos_15.label("dtd_cos_15"),
            func.max(ModelCoeff.version).over(partition_by=[ModelCoeff.origin, ModelCoeff.destination, ModelCoeff.carrier, ModelCoeff.is_one_way]).label("max_version_per_carrier"),
        )
        .filter(*base_filters)
    ).subquery()

    select_cols = [
        base.c.searchClass, base.c.airline, base.c.currency, base.c.version, base.c.type,
        base.c.Intercept, base.c.coefDate, base.c.coefDOW, base.c.coefDTD,
        base.c.v_season_1, base.c.v_season_2, base.c.v_season_3, base.c.v_season_4, base.c.v_season_5,
        base.c.dep_sin_1, base.c.dep_sin_2, base.c.dep_sin_3, base.c.dep_sin_4, base.c.dep_sin_5,
        base.c.dep_sin_6, base.c.dep_sin_7, base.c.dep_sin_8, base.c.dep_sin_9, base.c.dep_sin_10,
        base.c.dep_sin_11, base.c.dep_sin_12, base.c.dep_sin_13, base.c.dep_sin_14, base.c.dep_sin_15,
        base.c.dep_cos_1, base.c.dep_cos_2, base.c.dep_cos_3, base.c.dep_cos_4, base.c.dep_cos_5,
        base.c.dep_cos_6, base.c.dep_cos_7, base.c.dep_cos_8, base.c.dep_cos_9, base.c.dep_cos_10,
        base.c.dep_cos_11, base.c.dep_cos_12, base.c.dep_cos_13, base.c.dep_cos_14, base.c.dep_cos_15,
        base.c.dtd_sin_1, base.c.dtd_sin_2, base.c.dtd_sin_3, base.c.dtd_sin_4, base.c.dtd_sin_5,
        base.c.dtd_sin_6, base.c.dtd_sin_7, base.c.dtd_sin_8, base.c.dtd_sin_9, base.c.dtd_sin_10,
        base.c.dtd_sin_11, base.c.dtd_sin_12, base.c.dtd_sin_13, base.c.dtd_sin_14, base.c.dtd_sin_15,
        base.c.dtd_cos_1, base.c.dtd_cos_2, base.c.dtd_cos_3, base.c.dtd_cos_4, base.c.dtd_cos_5,
        base.c.dtd_cos_6, base.c.dtd_cos_7, base.c.dtd_cos_8, base.c.dtd_cos_9, base.c.dtd_cos_10,
        base.c.dtd_cos_11, base.c.dtd_cos_12, base.c.dtd_cos_13, base.c.dtd_cos_14, base.c.dtd_cos_15,
        base.c.max_version_per_carrier,
    ]

    query = db.query(*select_cols).select_from(base)
    if airline_list:
        query = query.filter(base.c.airline.in_(airline_list))
    query = query.filter(base.c.is_one_way == is_one_way)

    if requested_version in (None, -1):
        query = query.filter(base.c.version == base.c.max_version_per_carrier)
        version_value = {}
    else:
        target_version = case(
            (requested_version <= base.c.max_version_per_carrier, requested_version),
            else_=base.c.max_version_per_carrier,
        )
        query = query.filter(base.c.version == target_version)
        version_value = {}

    rows = query.all()
    cleaned_rows = []
    if requested_version in (None, -1):
        for row in rows:
            if row.airline not in version_value:
                version_value[row.airline] = row.version
            cleaned_rows.append(tuple(row)[:-1])  # drop helper column
    else:
        for row in rows:
            version_value[row.airline] = min(requested_version, row.max_version_per_carrier)
            cleaned_rows.append(tuple(row)[:-1])  # drop helper column
    return version_value, cleaned_rows

def trend_response(origin, destination, departure_date, model_version_req, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, request, params, user_id, all_product = False, search_id = None):

    search_class = [ cabin.value if type(cabin) != str else cabin for cabin in cabins ][:1]

    is_one_way = 1 
    if return_date:
        is_one_way = 0

    is_airline_list_passed = True

    if airline_list is None or airline_list == []:
        key = search_class[0] if search_class else None
        is_airline_list_passed = False
        if key:
            airline_list = ORIGIN_DESTINATIONS_CONFIG.get(f"{origin}_{destination}", {}).get("carriers", {}).get(key, [])
        else:
            airline_list = []
    
    app_name = get_app_name(request)
    if search_id == None:
        search_id = get_search_id(origin, destination, departure_date, model_version_req, return_date, search_class, agg_level, airline_list, include_summary, min_stops, max_stops, locale, db, params, user_id, app_name)

    if model_version_req == -1 or model_version_req is None:
        model_version = model_version_logic_new(db, origin, destination, airline_list, search_class)
    else:
        model_version = model_version_logic(db, origin, destination, model_version_req, airline_list, search_class)
        
    d1 = date.today()
    d2 = departure_date
    diff = (d2 - d1).days
    data = []
    seasonal = [0,0,0,0,0]
    season_column = [SeasonDefinition.idseason.label("idseason")]
    query_season = db.query( *season_column).filter(
    SeasonDefinition.departuredate == str(departure_date),
    )

    query_season =query_season.first()
    seasonal[int(query_season[0][0])-1] = 1
    result = None
    cabin = search_class[0]
    if agg_level=="airline" and airline_list:
        model_coeff_data = get_model_coefficients(origin, destination, model_version, search_class, airline_list, db, is_one_way)

        if not model_coeff_data and is_one_way == 0:
            model_coeff_result_1 = get_model_coefficients(origin, destination, model_version, search_class, airline_list, db, is_one_way=1)
            if model_coeff_result_1:
                model_coeff_result_2 = get_model_coefficients(destination, origin, model_version, search_class, airline_list, db, is_one_way=1)
                if model_coeff_result_2:
                    model_coeff_data = []
                    for entry_1 in model_coeff_result_1:
                        for entry_2 in model_coeff_result_2:
                            if entry_1[:5] == entry_2[:5]:
                                new_entry = entry_1[:5] + tuple(x + y for x, y in zip(entry_1[5:], entry_2[5:]))
                                model_coeff_data.append(new_entry)
                                break

        if not model_coeff_data and is_one_way == 1:
            model_coeff_result = get_model_coefficients(origin, destination, model_version, search_class, airline_list, db, is_one_way=0)
            model_coeff_data = []
            for item in model_coeff_result:
                divided_values = tuple(round((item[i] / 2), 6) if i >= 5 else item[i] for i in range(len(item)))
                model_coeff_data.append(divided_values)

        if model_coeff_data:
            non_stop = False
            if min_stops == 0 and max_stops == 0:
                non_stop = True
            if is_airline_list_passed:
                result = sc_twai_response(db, origin, destination, departure_date, return_date, cabin, airline_list, non_stop, agg_level)
            else:
                result = sc_twai_response(db, origin, destination, departure_date, return_date, cabin, [], non_stop, agg_level)

        if result is not None and result.get("items"):
            data = _build_trend_data_for_coefficients(data, model_coeff_data, result, cabin, airline_list, d1, d2, diff, seasonal, departure_date, include_summary, db, is_one_way)

    if agg_level=="airline" and not data:
        candidate_origins = _get_candidate_region_origins(origin, destination)
        if candidate_origins:
            region_coeff_data, region_airline_list = _get_region_model_coefficients(db, candidate_origins, [destination], model_version, search_class, airline_list, is_one_way)
            if region_coeff_data:
                if result is None or not result.get("items"):
                    non_stop = False
                    if min_stops == 0 and max_stops == 0:
                        non_stop = True
                    airlines = []
                    if airline_list:
                        airlines = airline_list
                    if is_airline_list_passed:
                        result = sc_twai_response(db, origin, destination, departure_date, return_date, cabin, airlines, non_stop, agg_level)
                    else:
                        result = sc_twai_response(db, origin, destination, departure_date, return_date, cabin, [], non_stop, agg_level)
                if result is not None and result.get("items"):
                    if airline_list:
                        region_airline_list = airline_list
                    data = _build_trend_data_for_coefficients(data, region_coeff_data, result, cabin, region_airline_list, d1, d2, diff, seasonal, departure_date, include_summary, db, is_one_way)

    if agg_level=="airline" and not data:
        candidate_destinations = _get_candidate_region_destinations(origin, destination)
        if candidate_destinations:
            region_coeff_data, region_airline_list = _get_region_model_coefficients(db, [origin], candidate_destinations, model_version, search_class, airline_list, is_one_way)
            if region_coeff_data:
                if result is None or not result.get("items"):
                    non_stop = False
                    if min_stops == 0 and max_stops == 0:
                        non_stop = True
                    airlines = []
                    if airline_list:
                        airlines = airline_list
                    if is_airline_list_passed:
                        result = sc_twai_response(db, origin, destination, departure_date, return_date, cabin, airlines, non_stop, agg_level)
                    else:
                        result = sc_twai_response(db, origin, destination, departure_date, return_date, cabin, [], non_stop, agg_level)
                if result is not None and result.get("items"):
                    if airline_list:
                        region_airline_list = airline_list
                    data = _build_trend_data_for_coefficients(data, region_coeff_data, result, cabin, region_airline_list, d1, d2, diff, seasonal, departure_date, include_summary, db, is_one_way)
    if all_product == True:
        return data
    
    temp_serialized=json.dumps(data, default=str)
    response_to_save=ScfiTrendResponse(response=temp_serialized,created_at=datetime.now(),user_id=user_id,search_id=search_id, app=app_name)
    db.add(response_to_save)
    db.commit()



    resp = {
        # "pagination": {
        # 	"pageSize": temp['size'],
        # 	"pageNum": temp['page'],
        # 	"total": temp['total']
        # },
        "items": data,
        "search": {
            "searchId": search_id,
            "searchDate": str(date.today()),
            "modelVersion": model_version_req, 
            "origin": origin,
            "destination": destination,
            "departureDate": departure_date,
            "returnedDate": return_date, 
            "minStops": min_stops,
            "maxStops": max_stops,
            "locale": locale,
            "aggregate": 'airline',
            "includeSummary": include_summary,
            "searchClass": search_class,
            "airline": airline_list
        }

    }
    
    return resp

def trend_response_new(origin, destination, departure_date, model_version, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, request, params, is_one_way, user_id, all_product = False, search_id = None):
    
    resp = None
    if search_id:
        columns_response = [ScfiTrendResponse.search_id.label("search_id"),
                                    ScfiTrendResponse.response.label("response")]
        query_response = db.query( *columns_response).filter(
                                    ScfiTrendResponse.search_id==search_id)

        query_response = query_response.order_by(ScfiTrendResponse.created_at.desc())
        search_response = query_response.first()

        if search_response:
            try:
                data=json.loads(search_response.response)
                resp = {
                    "items": data,
                    "search": {
                        "searchId": search_id,
                        "searchDate": str(date.today()),
                        "modelVersion": model_version, 
                        "origin": origin,
                        "destination": destination,
                        "departureDate": departure_date,
                        "returnedDate": return_date, 
                        "minStops": min_stops,
                        "maxStops": max_stops,
                        "locale": locale,
                        "aggregate": 'airline',
                        "includeSummary": include_summary,
                        "searchClass": cabins,
                        "airline": airline_list
                    }
                }
            
            except Exception as e:
                logger.error(f"Error occured while Getting data from Scfi Price Respose table: {e}")

        else:
            resp = trend_response(origin, destination, departure_date, model_version, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)

    return resp
