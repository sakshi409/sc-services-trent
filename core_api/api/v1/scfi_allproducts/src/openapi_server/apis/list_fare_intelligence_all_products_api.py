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
	HTTPException,
	Request
)

from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.all_products_response import AllProductsResponse
from openapi_server.security_api import get_token_apikey


from sqlalchemy.orm import Session
from fastapi_pagination import Page, Params
from fastapi_pagination.ext.sqlalchemy import paginate
import logging
import sqlalchemy
from sqlalchemy import func
import json, os
from datetime import date, datetime
from openapi_server.shared.models.database import get_db
from openapi_server.models.search_class_enum import SearchClassEnum 
from openapi_server.models.aggregate_level_enum import AggregateLevelEnum 
from openapi_server.shared.core.score_logic import score_response
from openapi_server.shared.core.price_logic import price_response
from openapi_server.shared.core.trend_logic import trend_response
from openapi_server.shared.core.summary_logic import summary_response
from openapi_server.shared.core.search_id import get_search_id, get_app_name
from fastapi.responses import JSONResponse
from openapi_server.shared.models.infare_request import ScfiAllProductResponse


logger = logging.getLogger(__name__)
router = APIRouter()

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

@router.get(
    "/api/v1/scfi/all_products/",
    responses={
        200: {"model": AllProductsResponse, "description": "OK"},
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
    tags=["listFareIntelligenceAllProducts"],
    summary="List Fare Intelligence AllProducts",
    response_model_by_alias=True,
)
async def list_fare_intelligence_all_products(
	request: Request,
	origin: str = Query(...,alias="origin", description="Origin airport short code for which you want to search for."),
	destination: str = Query(...,alias="destination", description="Destination airport short code for which you want to search for."),
	departure_date: date = Query(...,alias="departureDate", description="Date of departure"),
	model_version: float = Query(None,alias="modelVersion", description="The results will be based on provided model version, if not provided it will based on latest version."),
	return_date: date = Query(None, alias="returnedDate", description="Date of return"),
	search_class: List[SearchClassEnum] = Query(default=[SearchClassEnum.ECONOMY], alias="searchClass", description="Cabin, e.g. E for Economy, B for Business. Refer SearchClassEnum for more details."),
	agg_level: AggregateLevelEnum = Query(default=AggregateLevelEnum.AIRLINE,alias="aggregate", description="Prices will be aggregated at airline level. Please refer AggregateEnum for more details.  "),
	airline: List[str] = Query(None,alias="airline", description="List of airline(short code) for which you want to filter the results."),
	include_summary: bool = Query(False, alias="includeSummary", description="The results will include summary aggregated at market level. Required aggregate is set to \&quot;Airline\&quot;."),
	min_stops: Union[int, None] = Query(default=None, ge=0, le=4, alias="minStops", description="The results will be filtered for the provided minimum number of stops."),
	max_stops: Union[int, None] = Query(default=None, ge=0, le=4,alias="maxStops", description="The results will be filtered for the provided maximum number of stops."),
	re_calculate: bool = Query(False, alias="reCalculate", description="when received as true the API should recalculate and save a new record in score table with same search ID"),
	locale: str = Query("en-US", alias="locale", description="Set to the locale for which you want to filter the results. e.g. \&quot;en-US\&quot; for USA."),
	db: Session = Depends(get_db),
	params: Params = Depends(),
  	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> AllProductsResponse:
	"""Lists Fare Intelligence AllProducts for searched query parameters. Filter the list by passing &#x60;airline&#x60;, &#x60;minStops&#x60; and &#x60;maxStops&#x60;. Paginate the list of Prices returned using the &#x60;page&#x60; and &#x60;size&#x60; query parameters"""
    
	try:
		## validations
		
		if return_date:
			if return_date < departure_date:
				return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Return date can't be lesser than Departure date."},)
				

		if min_stops != None and max_stops != None:
			if max_stops < min_stops:
				return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Max stops can't be lesser than min stops"},)
				

		origin = origin.upper()
		destination = destination.upper()
		if origin == destination:
			return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Origin and destination can't be same."},)
		
		if airline is None or airline == []:
			key = search_class[0] if search_class else None
			if key:
				airline = ORIGIN_DESTINATIONS_CONFIG.get(f"{origin}_{destination}", {}).get("carriers", {}).get(key, [])
			else:
				airline = []
					
		temp = params.dict()
		all_product = True
		app_name = get_app_name(request)
		search_id = get_search_id(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, locale, db, params, user_id, app_name)

		price_resp = price_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)
		score_resp = score_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)
		trend_resp = trend_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)
		summary_resp = summary_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)

		price_resp_1=json.dumps(price_resp, default=str)
		score_resp_1 = json.dumps(score_resp, default=str)
		trend_resp_1 = json.dumps(trend_resp, default=str)
		summary_resp_1 = json.dumps(summary_resp, default=str)
		response_to_save=ScfiAllProductResponse(price_response_data=price_resp_1, score_response_data = score_resp_1, trend_response_data = trend_resp_1, summary_response_data = summary_resp_1,created_at=datetime.now(),user_id=user_id,search_id=search_id, app=app_name)
		db.add(response_to_save)
		db.commit()
		
		resp = {
			"items": {
				"price": price_resp,
				"score": score_resp,
				"trend": trend_resp,
				"trendSummary": summary_resp
			},
			"pagination": {
				"pageSize": temp["size"],
				"pageNum": temp["page"],
				# "total": temp['total']
			},
			"search": {
				"aggregate": agg_level,
				"airline": airline,
				"departureDate": departure_date,
				"destination": destination,
				"includeSummary": include_summary,
				"locale": locale,
				"maxStops": max_stops,
				"minStops": min_stops,
				"origin": origin,
				"returnedDate": return_date,
				"searchClass": search_class,
				"searchId": search_id,
				"searchDate": str(date.today()),
				"modelVersion": model_version
			}
			}

		return AllProductsResponse(**resp)

	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		raise HTTPException(500, "Internal Server Error.")