from openapi_server.shared.models.model_files import ModelCoeff
from fastapi_pagination import paginate
from .search_id import get_search_id, get_app_name
from sqlalchemy import union_all, func
import sqlalchemy
from sqlalchemy.orm import Session
import json
from datetime import date, datetime, timedelta
import pandas as pd
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.infare_request import SearchRequest,ScfiPriceResponse
from openapi_server.shared.core.infare_model_scoring import model_version_logic, stops_list_func
from openapi_server.shared.core.twai_request import sc_twai_response
import numpy as np
import os
import requests
import logging

logger = logging.getLogger(__name__)

RESULTCOUNT = int(os.getenv("RESULT_COUNT", "20"))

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

min_percentile = 25
max_percentile = 75

def calculate_price_range(price_values, min_percentile, max_percentile):
    most_price_range_min = np.percentile(price_values, (50 - min_percentile/2))
    most_price_range_max = np.percentile(price_values, (50 + max_percentile/2))
    return most_price_range_min, most_price_range_max

def closest_number(arr, target):
    closest_num = None
    min_diff = float('inf')
    for num in arr:
        diff = abs(num - target)
        if diff < min_diff:
            min_diff = diff
            closest_num = num
    return closest_num

def get_temp_items_twai(prices, temp):
    min_carrier = min(prices, key=lambda x: x["low"])["airline"]
    max_carrier = max(prices, key=lambda x: x["high"])["airline"]
    price_values = [item["median"] for item in prices]
    median = sum(price_values)/len(price_values)
    most_price_min, most_price_max = calculate_price_range(price_values, min_percentile, max_percentile)
    most_price_range_min = closest_number(price_values, most_price_min)
    most_price_range_max = closest_number(price_values, most_price_max)
                 
    temp["aggregate"] = "market"
    temp["airline"] = None
    temp["high"] = max(prices, key=lambda x: x["high"])["high"]
    temp["low"] = min(prices, key=lambda x: x["low"])["low"]
    temp["median"] = median
    temp["maxCarrier"] = max_carrier
    temp["minCarrier"] = min_carrier
    temp["mostPriceRangeMin"] = most_price_range_min
    temp["mostPriceRangeMax"] = most_price_range_max

    return temp

def get_query(db: Session, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops, observation_days):
    selected_columns = [ 
        InfarePrice.search_class.label("searchClass"),
        InfarePrice.observation_date.label('updated'),
        InfarePrice.price_max.label('high'),
        InfarePrice.price_min.label('low'),
        InfarePrice.price_avg.label('median'),
        InfarePrice.airline_key.label('airline_key'),
        func.row_number().over(partition_by=InfarePrice.airline_key, order_by=InfarePrice.observation_date.desc()).label('rn')
        ]
    
    if agg_level == "airline":
        selected_columns.append(
            InfarePrice.carrier.label("airline")	
        )
    else:
        selected_columns.append(
            sqlalchemy.sql.expression.bindparam("airline", None), 
        )



    subquery = db.query( *selected_columns).filter( 
            InfarePrice.origin == origin,  
            InfarePrice.destination == destination,
            InfarePrice.outbound_departure_date == departure_date,
            InfarePrice.currency == "USD",
        )

    is_one_way = 1 
    if return_date:
        is_one_way =0
        subquery = subquery.filter(
            InfarePrice.inbound_departure_date == return_date, 
            InfarePrice.is_one_way == is_one_way)
    else:
        subquery = subquery.filter(
            InfarePrice.is_one_way == is_one_way	
            )

    subquery = subquery.filter(InfarePrice.search_class.in_(search_class))

    if airline:
        subquery = subquery.filter(InfarePrice.carrier.in_(airline)) 

    if min_stops != None or max_stops != None:
        integer_array = stops_list_func(min_stops, max_stops)
        subquery = subquery.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))

    subquery = subquery.subquery()

    subquery_columns = [sqlalchemy.sql.expression.bindparam("aggregate", agg_level),
        sqlalchemy.sql.expression.bindparam("currency", "USD"),
        subquery.c.searchClass.label("searchClass"),
        subquery.c.updated.label("updated"),
        subquery.c.high.label("high"),
        subquery.c.low.label("low"),
        subquery.c.median.label("median"),
        subquery.c.airline.label("airline"),
        ]
    
    if observation_days > 1:
        query = db.query(*subquery_columns).filter(subquery.c.rn < observation_days)
    else:
        query = db.query(*subquery_columns).filter(subquery.c.rn == observation_days)

    return query


def one_way_adjustment_func(db: Session, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops, observation_days):
    selected_columns = [ 
        InfarePrice.search_class.label("searchClass"),
        InfarePrice.observation_date.label('updated'),
        InfarePrice.price_max.label('high'),
        InfarePrice.price_min.label('low'),
        InfarePrice.price_avg.label('median'),
        InfarePrice.airline_key.label('airline_key'),
        func.row_number().over(partition_by=InfarePrice.airline_key, order_by=InfarePrice.observation_date.desc()).label('rn')
        ]
    
    if agg_level == "airline":
        selected_columns.append(
            InfarePrice.carrier.label("airline")	
        )
    else:
        selected_columns.append(
            sqlalchemy.sql.expression.bindparam("airline", None), 
        )


    is_one_way =0
    subquery = db.query( *selected_columns).filter( 
            InfarePrice.origin == origin,  
            InfarePrice.destination == destination,
            InfarePrice.outbound_departure_date == departure_date,
            InfarePrice.currency == "USD",
            InfarePrice.inbound_departure_date == return_date, 
            InfarePrice.is_one_way == is_one_way,
        )

    subquery = subquery.filter(InfarePrice.search_class.in_(search_class))

    if airline:
        subquery = subquery.filter(InfarePrice.carrier.in_(airline)) 

    if min_stops != None or max_stops != None:
        integer_array = stops_list_func(min_stops, max_stops)
        subquery = subquery.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))

    subquery = subquery.subquery()

    subquery_columns = [sqlalchemy.sql.expression.bindparam("aggregate", agg_level),
        sqlalchemy.sql.expression.bindparam("currency", "USD"),
        subquery.c.searchClass.label("searchClass"),
        subquery.c.updated.label("updated"),
        (subquery.c.high / 2).label("high"),
        (subquery.c.low / 2).label("low"),
        (subquery.c.median / 2).label("median"),
        subquery.c.airline.label("airline"),
        ]
    
    if observation_days > 1:
        query = db.query(*subquery_columns).filter(subquery.c.rn < observation_days)
    else:
        query = db.query(*subquery_columns).filter(subquery.c.rn == observation_days)

    return query


def two_way_adjustment_func(db: Session, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops, observation_days):
    query1 = get_query(db, agg_level, origin, destination, departure_date, departure_date + timedelta(days=7), search_class, airline, min_stops, max_stops, observation_days)
    query2 = get_query(db, agg_level, destination, origin,  return_date, return_date + timedelta(days=7), search_class, airline, min_stops, max_stops, observation_days)

    if len(query1.all()) == 0 or len(query2.all()) == 0:
        if len(query1.all()) == 0:
            return query1
        else:
            return query2
        
    common_airlines_tup = db.query(query1.subquery().c.airline).intersect(db.query(query2.subquery().c.airline)).all()
    common_airlines = [code[0] for code in common_airlines_tup]
    
    u = union_all(query1, query2)
    aggregated_columns = [
        sqlalchemy.sql.expression.bindparam("aggregate", agg_level),
        sqlalchemy.sql.expression.bindparam("currency", "USD"),
        u.c.searchClass.label("searchClass"),
        func.max(u.c.updated).label("updated"),
        func.avg(u.c.high).label("high"),
        func.avg(u.c.low).label("low"),
        func.avg(u.c.median).label("median"),  
    ]
    if agg_level == "airline":
        aggregated_columns.append(
            u.c.airline.label("airline"),
        )
    else:
        aggregated_columns.append(
            sqlalchemy.sql.expression.bindparam("airline", None), 
        )

    result = db.query(*aggregated_columns).select_from(u).filter(u.c.airline.in_(common_airlines))

    if agg_level == "airline":
        result = result.group_by("airline").group_by("searchClass")

    return result


def aggregate_func(db, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops, observation_days):
    query1 = get_query(db, agg_level, origin, destination, departure_date, None, search_class, airline, min_stops, max_stops, observation_days)
    query2 = get_query(db, agg_level, destination, origin,  return_date, None, search_class, airline, min_stops, max_stops, observation_days)

    if len(query1.all()) == 0 or len(query2.all()) == 0:
        if len(query1.all()) == 0:
            return query1
        else:
            return query2
    common_airlines_tup = db.query(query1.subquery().c.airline).intersect(db.query(query2.subquery().c.airline)).all()
    common_airlines = [code[0] for code in common_airlines_tup]
    
    u = union_all(query1, query2)
    aggregated_columns = [
        sqlalchemy.sql.expression.bindparam("aggregate", agg_level),
        sqlalchemy.sql.expression.bindparam("currency", "USD"),
        u.c.searchClass.label("searchClass"),
        func.max(u.c.updated).label("updated"),
        func.sum(u.c.high).label("high"),
        func.sum(u.c.low).label("low"),
        func.sum(u.c.median).label("median"),  
    ]
    if agg_level == "airline":
        aggregated_columns.append(
            u.c.airline.label("airline"),
        )
    else:
        aggregated_columns.append(
            sqlalchemy.sql.expression.bindparam("airline", None), 
        )

    result = db.query(*aggregated_columns).select_from(u).filter(u.c.airline.in_(common_airlines))

    if agg_level == "airline":
        result = result.group_by("airline").group_by("searchClass")

    return result

def price_response(origin, destination, departure_date, model_version, return_date, cabins, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, request, params, user_id, all_product = False, search_id = None):
    try:
        search_class = [ cabin.value if type(cabin) != str else cabin for cabin in cabins ][:1]

        model_version = -1
        app_name = get_app_name(request)
        if search_id == None:
            search_id = get_search_id(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, locale, db, params, user_id, app_name)

        non_stop = False
        if min_stops ==0 and max_stops == 0:
            non_stop = True

        cabin = search_class[0]
        result = sc_twai_response(db, origin, destination, departure_date, return_date, cabin, airline, non_stop, agg_level)

        if agg_level == "market" and result["items"]:
            if cabin in result["items"] and result["items"][cabin] != []:
                data = get_temp_items_twai(result["items"][cabin], result["items"][cabin][0])
                result["items"][cabin].clear()
                result["items"][cabin].append(data)

        temp = {}
        temp["items"] = []

        if cabin in result["items"] and result["items"][cabin] != []:
            for item in result["items"][cabin]:
                temp["items"].append(item)

            if temp["items"] and agg_level == "airline" and include_summary and result["items"][cabin][0]:
                first_index = result["items"][cabin][0]
                filtered_items = [item for item in temp["items"] if item["searchClass"] == cabin]

                lowest_price = float("inf")
                lowest_entry = None
                if filtered_items:
                    for entry in filtered_items:
                        if entry['low'] < lowest_price:
                            lowest_price = entry['low']
                            lowest_entry = entry.copy()


                    temp["items"].append({
                        "airline": None,
                        "aggregate": "market",
                        "currency": first_index["currency"],
                        "high": lowest_entry['high'],
                        "low": lowest_entry['low'],
                        "median": lowest_entry['median'],
                        "searchClass": first_index["searchClass"],
                        "updated": first_index["updated"]
                    })

        temp = paginate(temp["items"], params)
        temp = temp.dict()
        items = temp["items"]

        if all_product == True:
            return temp['items']
            
        temp_serialized=json.dumps(temp, default=str)
        response_to_save=ScfiPriceResponse(response_data=temp_serialized,created_at=datetime.now(),user_id=user_id,search_id=search_id, app=app_name)
        db.add(response_to_save)
        db.commit()
    except Exception as e:
        logger.error(f"Error While saving the price response data to the table: {e}")
        raise

    resp = {
        "pagination": {
            "pageSize": temp['size'],
            "pageNum": temp['page'],
            "total": temp['total']
        },
        "items": items,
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
            "aggregate": agg_level,
            "includeSummary": include_summary,
            "searchClass": search_class,
            "airline": airline
        }

    }
    return resp


def price_response_new(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id):
    if search_id:
        columns_response = [ScfiPriceResponse.search_id.label("search_id"),
                                    ScfiPriceResponse.response_data.label("response_data")]
        query_response = db.query( *columns_response).filter(
                                    ScfiPriceResponse.search_id==search_id)

        query_response = query_response.order_by(ScfiPriceResponse.created_at.desc())
        search_response = query_response.first()

        if search_response:
            try:
                temp=json.loads(search_response.response_data)
                items = temp["items"]

                resp = {
                    "pagination": {
                        "pageSize": temp['size'],
                        "pageNum": temp['page'],
                        "total": temp['total']
                    },
                    "items": items,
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
                        "aggregate": agg_level,
                        "includeSummary": include_summary,
                        "searchClass": search_class,
                        "airline": airline
                    }

                }
                return resp
            except Exception as e:
                logger.error(f"Error occured while Getting data from Scfi Price Respose table: {e}")

        else:
            result = price_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)

            return result