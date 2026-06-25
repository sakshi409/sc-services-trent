# coding: utf-8

from typing import Dict, List, Union  # noqa: F401

from fastapi import (  # noqa: F401
	APIRouter,
	Body,
	Cookie,
	Depends,
	Form,
	Header,
	Path,
	Query,
	Response,
	Security,
	status,
	HTTPException
)

from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.filter_response import FilterResponse
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.security_api import get_token_apikey

from openapi_server.shared.models.model_files import ModelCoeff
from sqlalchemy.orm import Session
from fastapi_pagination import Page, Params
from fastapi_pagination.ext.sqlalchemy import paginate
import logging
import sqlalchemy
from sqlalchemy import func, union_all
import json
from datetime import date, datetime, timedelta
import pandas as pd
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.infare_request import SearchRequest,ScfiPriceResponse
from openapi_server.shared.models.database import get_db
from openapi_server.shared.core.airline_list_function import fetch_airline_list, airline_list_intersection
from openapi_server.models.search_class_enum import SearchClassEnum 
from openapi_server.models.aggregate_level_enum import AggregateLevelEnum 
from fastapi.responses import JSONResponse
from openapi_server.shared.core.infare_model_scoring import model_version_logic

logger = logging.getLogger(__name__)
router = APIRouter()

def get_query(db, origin, destination, search_class, departure_date, return_date):
	selected_columns = [
		InfarePrice.outbound_stop_over_count_list.label("stops"),
		# func.max(InfarePrice.outbound_stop_over_count_list).label("maxStops"),
		# func.min(InfarePrice.outbound_stop_over_count_list).label("minStops"),
		InfarePrice.carrier.label("airline"),
		InfarePrice.observation_date.label('updated'),
		func.row_number().over(partition_by=InfarePrice.airline_key, order_by=InfarePrice.observation_date.desc()).label('rn')
		]
	subquery = db.query( *selected_columns).filter( 
			InfarePrice.origin == origin,
			InfarePrice.destination == destination,
			InfarePrice.outbound_departure_date == departure_date,
			InfarePrice.search_class.in_(search_class),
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

	subquery = subquery.subquery()

	subquery_columns = [
		subquery.c.stops.label("stops"),
		subquery.c.airline.label("airline"),
		subquery.c.updated.label("updated"),
	]

	query = db.query(*subquery_columns).filter(
    subquery.c.rn == 1
)
	min_stops = []
	max_stops = []
	for i in query:
		if i is not None:
			if i["stops"] :
				min_stops.append(min(i["stops"]))
			if i["stops"]:
				max_stops.append(max(i["stops"]))
	
	airlines = [i["airline"] for i in query]
	# airline_list_model = fetch_airline_list(db, origin, destination, search_class,is_one_way,model_version)
	# airlines = airline_list_intersection(airline_list_db, airline_list_model)

	resp = {
		"minStops": min(min_stops) if len(min_stops) else 0,
		"maxStops": max(max_stops) if len(max_stops) else 0,
		# "airlines": [i["airline"] for i in query] 
		"airlines": airlines
		}

	return resp

def two_way_adjustment_func(db, origin, destination, search_class, departure_date, return_date):
	result_1 = get_query(db, origin, destination, search_class, departure_date, departure_date + timedelta(days=7))
	if result_1["airlines"]:
		result_2 = get_query(db, destination, origin, search_class, return_date, return_date + timedelta(days=7))
		if result_2["airlines"]:
			airline_1 = result_1["airlines"]
			airline_2 = result_2["airlines"]
			common_airlines = list(set(airline_1) & set(airline_2))
			min_stops = min(result_1["minStops"], result_2["minStops"])
			max_stops = max(result_1["maxStops"], result_2["maxStops"])
			resp = {
				"minStops": min_stops,
				"maxStops": max_stops, 
				"airlines": common_airlines
				}

		else:
			resp = {
				"minStops": 0,
				"maxStops": 0, 
				"airlines": []
				}

	else:
		resp = {
			"minStops": 0,
			"maxStops": 0, 
			"airlines": []
			}

	return resp

def aggregate_func(db, origin, destination, search_class, departure_date, return_date):
	selected_columns = [
		InfarePrice.outbound_stop_over_count_list.label("stops"),
		InfarePrice.carrier.label("airline"),
		InfarePrice.observation_date.label('updated'),
		func.row_number().over(partition_by=InfarePrice.airline_key, order_by=InfarePrice.observation_date.desc()).label('rn')
	]
	subquery1 = db.query( *selected_columns).filter(
		    InfarePrice.is_one_way == 1,
			InfarePrice.origin == origin,
			InfarePrice.destination == destination,
			InfarePrice.outbound_departure_date == departure_date,
			InfarePrice.search_class.in_(search_class),
			InfarePrice.currency == "USD",
		)
	subquery1 = subquery1.subquery()

	subquery1_columns = [
		subquery1.c.stops.label("stops"),
		subquery1.c.airline.label("airline"),
		subquery1.c.updated.label("updated"),
	]

	query1 = db.query(*subquery1_columns).filter(
    subquery1.c.rn == 1
	)
	

	subquery2 = db.query( *selected_columns).filter(
		    InfarePrice.is_one_way == 1, 
			InfarePrice.origin == destination,
			InfarePrice.destination == origin,
			InfarePrice.outbound_departure_date == return_date,
			InfarePrice.search_class.in_(search_class),
			InfarePrice.currency == "USD",
		)
	subquery2 = subquery2.subquery()

	subquery2_columns = [
		subquery2.c.stops.label("stops"),
		subquery2.c.airline.label("airline"),
		subquery2.c.updated.label("updated"),
	]

	query2 = db.query(*subquery2_columns).filter(
    subquery2.c.rn == 1
		)

	u = union_all(query1, query2)
	aggregated_columns = [
		func.max(u.c.stops).label("stops"),
	]
	result = db.query(*aggregated_columns).select_from(u).group_by("airline")
	min_stops = []
	max_stops = []
	for i in result:
		if i is not None:
			if i["stops"]:
				min_stops.append(min(i["stops"]))
			if i["stops"]:
				max_stops.append(max(i["stops"]))

	query1_airlines = [i["airline"] for i in query1]
	query2_airlines = [i["airline"] for i in query2]

	airlines = list(set(query1_airlines) & set(query2_airlines))
	resp = {
		"minStops": min(min_stops) if len(min_stops) else 0,
		"maxStops": max(max_stops) if len(max_stops) else 0,
		"airlines": airlines
		}
	
	return resp

@router.get(
	"/api/v1/scfi/filter/",
	responses={
		200: {"model": FilterResponse, "description": "OK"},
		401: {"model": HTTPAuthenticationError, "description": "Unauthorized."},
		404: {"description": "Not found. Verify that the request URL is spelled correctly and that the API you are trying to access exists."},
		405: {"description": "Method Not Allowed."},
		422: {"model": HTTPValidationError, "description": "Unprocessable Entity."},
		429: {"model": HTTPTooManyRequestsError, "description": "Too many requests."},
		500: {"description": "Internal Server Error."},
		502: {"description": "Bad Gateway."},
		503: {"description": "Service Unavailable."},
		504: {"description": "Gateway Timeout."},
	},
	tags=["listFareIntelligenceFilter"],
	summary="List Fare Intelligence Filter",
	response_model_by_alias=True,
)
async def list_fare_intelligence_trend_summary(
	origin: str = Query(...,alias="origin", description="Origin airport short code for which you want to search for."),
	destination: str = Query(...,alias="destination", description="Destination airport short code for which you want to search for."),
	departure_date: date = Query(...,alias="departureDate", description="Date of departure"),
	return_date: date = Query(None, alias="returnedDate", description="Date of return"),
	model_version: float = Query(None,alias="modelVersion", description="The results will be based on provided model version, if not provided it will based on latest version."),
	search_class: List[SearchClassEnum] = Query(default=[SearchClassEnum.ECONOMY], alias="searchClass", description="Cabin, e.g. E for Economy, B for Business. Refer SearchClassEnum for more details."),
	db:Session = Depends(get_db),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> FilterResponse:
	"""Lists Fare Intelligence Filters for searched query parameters."""
	try:
		## validations
		if return_date:
			if return_date < departure_date:
				return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Return date can't be lesser than Departure date."},)

		origin = origin.upper()
		destination = destination.upper()

		if origin == destination:
			return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Origin and destination can't be same."},)

		is_one_way=0
		if return_date == None:
			is_one_way = 1
		resp = get_query(db, origin, destination, search_class, departure_date, return_date)
		if resp["airlines"] == [] and is_one_way == 1:
			resp = get_query(db, origin, destination, search_class, departure_date, departure_date + timedelta(days=7))
		if resp["airlines"] == [] and is_one_way == 0:
			resp = aggregate_func(db, origin, destination, search_class, departure_date, return_date)
		if resp["airlines"] == [] and is_one_way == 0:
			resp = two_way_adjustment_func(db, origin, destination, search_class, departure_date, return_date)
		else:
			resp = resp

		return FilterResponse(**resp) 
	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		raise HTTPException(500, "Internal Server Error.")




