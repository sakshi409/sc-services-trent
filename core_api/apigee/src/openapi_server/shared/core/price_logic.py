from openapi_server.shared.models.model_files import ModelCoeff
from fastapi_pagination.ext.sqlalchemy import paginate
from .search_id import get_search_id
from sqlalchemy import union_all, func
import sqlalchemy
from sqlalchemy.orm import Session
import json
from datetime import date, datetime
import pandas as pd
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.infare_request import SearchRequest,ScfiPriceResponse
from openapi_server.shared.core.infare_model_scoring import model_version_logic, stops_list_func
import numpy as np

min_percentile = 25  # Change this value to the desired percentile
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

def get_temp_items(prices, temp):
    first_index = temp["items"][0]
    temp["items"].clear()
    temp["items"].append(first_index)
            
    min_carrier = min(prices, key=lambda x: x["low"])["airline"]
    max_carrier = max(prices, key=lambda x: x["high"])["airline"]
    price_values = [price["median"] for price in prices]
    median = sum(price_values)/len(price_values)
    most_price_min, most_price_max = calculate_price_range(price_values, min_percentile, max_percentile)
    most_price_range_min = closest_number(price_values, most_price_min)
    most_price_range_max = closest_number(price_values, most_price_max)

    for key in temp:
        if key=='items':
            for idx in range(len(temp[key])):
                temp[key][idx]=dict(temp[key][idx])
                            
    temp["items"][0]["aggregate"] = "market"
    temp["items"][0]["airline"] = None
    temp["items"][0]["high"] = max(prices, key=lambda x: x["high"])["high"]
    temp["items"][0]["low"] = min(prices, key=lambda x: x["low"])["low"]
    temp["items"][0]["median"] = median
    temp["items"][0]["maxCarrier"] = max_carrier
    temp["items"][0]["minCarrier"] = min_carrier
    temp["items"][0]["mostPriceRangeMin"] = most_price_range_min
    temp["items"][0]["mostPriceRangeMax"] = most_price_range_max
    items = temp["items"]
    return items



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

def price_response(origin, destination, departure_date, model_version, return_date, cabins, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, params, user_id, search_id = None):
    
    search_class = [ cabin.value if type(cabin) != str else cabin for cabin in cabins ] # for enum <-> str related issue

    # model_version = model_version_logic(db, origin, destination, model_version)
    model_version = -1
    is_one_way=0
    if return_date == None:
        # return_date = departure_date
        is_one_way = 1

    if search_id == None:
        search_id = get_search_id(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, locale, db, params, user_id)

    columns_response = [ScfiPriceResponse.search_id.label("search_id"),
                        ScfiPriceResponse.response_data.label("response_data")]
    query_response = db.query( *columns_response).filter(
                                # ScfiPriceResponse.user_id==user_id,
                                ScfiPriceResponse.search_id==search_id)

    query_response = query_response.order_by(ScfiPriceResponse.created_at.desc())

    if return_date == departure_date:
        return_date = None
    
    search_response = query_response.first()
    
    if (search_response is None) or (re_calculate == True) :
        observation_days = 1
        if agg_level == "market":
            prices = get_query(db, "airline", origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops, observation_days)
            temp = paginate(prices,params)
            temp = temp.dict()
            if temp["items"] == [] and is_one_way == 0:
                prices = aggregate_func(db, "airline", origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops, observation_days)
                temp = paginate(prices,params)
                temp = temp.dict()
            else:
                temp = temp
                prices = prices
            
            if temp["items"]:
                items = get_temp_items(prices, temp)
            else:
                items = temp["items"]

        else:
            query = get_query(db, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops, observation_days)
            temp=paginate(query,params)
            temp = temp.dict()
            if temp["items"] == [] and is_one_way == 0:
                query = aggregate_func(db, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops, observation_days)
                temp = paginate(query,params)
                temp = temp.dict()
            else:
                temp = temp 
            items = temp["items"]
            for key in temp:
                if key=='items':
                    for idx in range(len(temp[key])):
                        temp[key][idx]=dict(temp[key][idx])
        
        temp_serialized=json.dumps(temp, default=str)
        response_to_save=ScfiPriceResponse(response_data=temp_serialized,created_at=datetime.now(),user_id=user_id,search_id=search_id)
        db.add(response_to_save)
        db.commit()
    else:
        temp = search_response.response_data
        temp=json.loads(temp)
        items = temp['items']

    if agg_level == "airline" and include_summary:
        query = get_query(db, "market", origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops)
        result = query.first()
        if result is not None:
            items.append(result)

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
