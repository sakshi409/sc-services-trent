from fastapi_pagination.ext.sqlalchemy import paginate
from .search_id import get_search_id, get_app_name

import sqlalchemy
from sqlalchemy import func, union_all
from sqlalchemy.orm import Session
import json
import enum
from datetime import date, datetime, timedelta
import pandas as pd
import numpy as np
from openapi_server.shared.models.model_files import ModelCoeff, SeasonDefinition
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.infare_request import SearchRequest,ScfiTrendSummaryResponse
from openapi_server.shared.core.infare_model_scoring import data_scoring, model_version_logic, stops_list_func
from openapi_server.shared.core.airline_list_function import fetch_airline_list, airline_list_intersection
from openapi_server.models.search_class_enum import SearchClassEnum 
from openapi_server.models.aggregate_level_enum import AggregateLevelEnum 
from openapi_server.shared.core.prediction_adjustment_logic import prediction_adjustment_response,  get_all_prices, get_model_coefficients, get_all_prices_round_trip_spl
from openapi_server.shared.core.trend_logic import trend_response
import logging, os

logger = logging.getLogger(__name__)

origin_config_env = os.getenv("ORIGIN_DESTINATIONS_CONFIG")
try:
    if origin_config_env and os.path.exists(origin_config_env):
        # The env var points to a file path
        with open(origin_config_env, "r") as f:
            ORIGIN_DESTINATIONS_CONFIG = json.load(f)
    else:
        with open("C:/Users/cbollu/seatcash/sc-services/ORIGIN_DESTINATIONS_CONFIG.json") as f:
            ORIGIN_DESTINATIONS_CONFIG = json.load(f)
except Exception as e:
    logger.error(f"Error loading ORIGIN_DESTINATIONS_CONFIG: {e}")
    ORIGIN_DESTINATIONS_CONFIG = {}

def get_query(db: Session, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops):
    selected_columns = [
            InfarePrice.carrier.label("airline")
        ]


    query = db.query( *selected_columns).filter( 
            InfarePrice.origin == origin,  
            InfarePrice.destination == destination,
            InfarePrice.outbound_departure_date == departure_date,
            InfarePrice.currency == "USD",
    
        )

    is_one_way = 1 
    if return_date:
        is_one_way =0
        query = query.filter(
            InfarePrice.inbound_departure_date == return_date, 
            InfarePrice.is_one_way == is_one_way)
    else:
        query = query.filter(
            InfarePrice.is_one_way == is_one_way	
            )


    query = query.filter(InfarePrice.search_class.in_(search_class))
    if airline:
        query = query.filter(InfarePrice.carrier.in_(airline)) 

    if min_stops != None or max_stops != None:
        integer_array = stops_list_func(min_stops, max_stops)
        query = query.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))
    
    query = query.group_by(InfarePrice.search_class)
    # query = query.group_by(InfarePrice.currency)
    query = query.group_by(InfarePrice.carrier)
    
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
    query2 = query2.group_by(InfarePrice.carrier)

    u = union_all(query1,query2)

    aggregated_columns = [u.c.airline.label("airline")]

    result = db.query( *aggregated_columns).select_from(u)

    return result


def trendline(data, order=1):
    index = [ i for i in range(len(data))]
    trend_dir='flat'
    if len(index) == 1:
        return trend_dir
    coeffs = np.polyfit(index,data, order)
    slope = coeffs[-2]
    trend_indication = float(slope)

    if trend_indication>0:
        trend_dir='asc'
    elif trend_indication<0:
        trend_dir='desc'
    return trend_dir


def summary_response(origin, destination, departure_date, model_version_req, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, request, params, user_id, all_product = False, search_id = None):

    search_class = [ cabin.value if type(cabin) != str else cabin for cabin in cabins ][:1]

    if airline_list is None or airline_list == []:
        key = search_class[0] if search_class else None
        if key:
            airline_list = ORIGIN_DESTINATIONS_CONFIG.get(f"{origin}_{destination}", {}).get("carriers", {}).get(key, [])
        else:
            airline_list = []
    
    app_name = get_app_name(request)
    if search_id == None:
        search_id = get_search_id(origin, destination, departure_date, model_version_req, return_date, search_class, agg_level, airline_list, include_summary, min_stops, max_stops, locale, db, params, user_id, app_name)
    
    updated_data = []
    response = trend_response(origin, destination, departure_date, model_version_req, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product = True, search_id=search_id)
    unique_airlines = set()

    if response:
        for item in response:
            if item["airline"]:
                unique_airlines.add(item["airline"])
                
        cabin = search_class[0]
        # for cabin in unique_searchclases:
        for carrier in unique_airlines:
            # Filter matching item
            filtered_items = [item for item in response if item["searchClass"] == cabin and item["airline"] == carrier]
            
            if filtered_items:
                min_prices, max_prices, avg_prices = [], [], []
                for data in filtered_items[0].get("data", ""):
                    avg_prices.append(data["predictionAvg"])
                    max_prices.append(data["predictionMax"])
                    min_prices.append(data["predictionMin"])
                
                if len(min_prices):
                    trend_dir = trendline(min_prices)
                    updated_data.append({
                        "trend": trend_dir,
                        "updated": date.today(),
                        "searchClass":cabin,
                        "airline": carrier,
                        "aggregate": "airline",
                        "currency": "USD"
                        })
        if include_summary:
            filtered_items = [item for item in response if item["aggregate"] == "market" and item["airline"] == None]
            if filtered_items:
                min_prices, max_prices, avg_prices = [], [], []
                for data in filtered_items[0].get("data", ""):
                    avg_prices.append(data["predictionAvg"])
                    max_prices.append(data["predictionMax"])
                    min_prices.append(data["predictionMin"])
                
                if len(min_prices):
                    trend_dir = trendline(min_prices)
                    updated_data.append({
                        "trend": trend_dir,
                        "updated": date.today(),
                        "searchClass": filtered_items[0].get("searchClass", ""),
                        "airline": None,
                        "aggregate": "market",
                        "currency": "USD"
                        })
    
    if all_product == True:
        return updated_data
    
    temp_serialized=json.dumps(updated_data, default=str)
    response_to_save=ScfiTrendSummaryResponse(response=temp_serialized,created_at=datetime.now(),user_id=user_id,search_id=search_id, app=app_name)
    db.add(response_to_save)
    db.commit()

    resp = {
        "pagination": {
            "pageSize": 50,
            "pageNum": 1,
            "total": len(updated_data)
        },
        "items": updated_data,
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
            "aggregate": agg_level,
            "includeSummary": include_summary,
            "searchClass": search_class,
            "airline": airline_list
        }

    }
    return resp

def summary_response_new(origin, destination, departure_date, model_version_req, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, request, params, user_id, all_product = False, search_id = None):
    resp = None
    if search_id:
        columns_response = [ScfiTrendSummaryResponse.search_id.label("search_id"), 
                            ScfiTrendSummaryResponse.response.label("response")]
        query_response = db.query( *columns_response).filter(
                                    ScfiTrendSummaryResponse.search_id==search_id)

        query_response = query_response.order_by(ScfiTrendSummaryResponse.created_at.desc())
        search_response = query_response.first()

        if search_response:
            try:
                updated_data=json.loads(search_response.response)
                resp = {
                    "pagination": {
                        "pageSize": 50,
                        "pageNum": 1,
                        "total": len(updated_data)
                    },
                    "items": updated_data,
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
                        "aggregate": agg_level,
                        "includeSummary": include_summary,
                        "searchClass": cabins,
                        "airline": airline_list
                    }
                }
            
            except Exception as e:
                logger.error(f"Error occured while Getting data from Scfi Trend Summary Response table: {e}")

        else:
            resp = summary_response(origin, destination, departure_date, model_version_req, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)

    return resp
