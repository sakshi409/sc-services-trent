# coding: utf-8

from typing import Dict, List  # noqa: F401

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
from fastapi.responses import JSONResponse
from fastapi_pagination import Page, Params

from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.trend_response import TrendResponse
from openapi_server.security_api import get_token_apikey

from openapi_server.shared.models.infare_request import SearchRequest,ScfiTrendResponse
from openapi_server.shared.models.database import get_db
from sqlalchemy.orm import Session
from datetime import date, datetime
import json
import logging
from openapi_server.shared.core.trend_logic import trend_response, trend_response_new

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get(
	"/api/v1/scfi/trend/{id}",
	responses={
		200: {"model": TrendResponse, "description": "OK"},
		401: {"model": HTTPAuthenticationError, "description": "Unauthorized"},
		403: {"description": "Forbidden"},
		404: {"description": "Not Found"},
		405: {"description": "Method Not Allowed"},
		422: {"model": HTTPValidationError, "description": "Unprocessable Entity (WebDAV)"},
		429: {"model": HTTPTooManyRequestsError, "description": "Too Many Requests"},
		500: {"description": "Internal Server Error"},
		502: {"description": "Bad Gateway"},
		503: {"description": "Service Unavailable"},
		504: {"description": "Gateway Timeout"},
	},
	tags=["listFareIntelligenceTrendById"],
	summary="List Fare Intelligence Trend By Id",
	response_model_by_alias=True,
)
async def get_api_v1_scfi_trend_id(
	request: Request,
	id: str = Path(..., description="Search Id"),
	re_calculate: bool = Query(False, alias="reCalculate", description="when received as true the API should recalculate and save a new record in score table with same search ID"),
	include_summary: bool = Query(False, alias="includeSummary", description="The results will include summary aggregated at market level. Required aggregate is set to \&quot;Airline\&quot;."),
	db:Session = Depends(get_db),
	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> TrendResponse:
	"""Lists Fare Intelligence Trend By Id"""
	try:
		selected_columns_search = [
				SearchRequest.id,
				SearchRequest.origin,
				SearchRequest.destination,
				SearchRequest.departure_date,
				SearchRequest.model_version,
				SearchRequest.return_date,
				SearchRequest.search_class,
				SearchRequest.agg_level,
				SearchRequest.carrier,
				SearchRequest.min_stops,
				SearchRequest.max_stops,
				SearchRequest.locale,
				SearchRequest.page,
				SearchRequest.size,
				SearchRequest.is_one_way,
				SearchRequest.include_summary
			]
		query_request_search = db.query(*selected_columns_search).filter( 
				SearchRequest.id == id, 
				SearchRequest.user_id == user_id
		)
		response_search = query_request_search.first()
		if response_search is None:
			return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail": "Not found"},)
		search_id = response_search[0]
		origin = response_search[1]
		destination = response_search[2]
		departure_date = response_search[3]
		model_version = response_search[4]
		return_date = response_search[5]
		search_class = response_search[6]
		agg_level = response_search[7]
		airline = response_search[8]
		min_stops = None if response_search[9] == -1 else response_search[9] 
		max_stops = None if response_search[10] == -1 else response_search[10]
		locale = response_search[11]
		params = Params(page=response_search[12],size=response_search[13])
		is_one_way = response_search[14]
		include_summary_req = response_search[15]

		include_summary = include_summary_req or include_summary

		if is_one_way == 1:
			return_date = None
		
		all_product = False
		if re_calculate == True:
			resp = trend_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)	
		else:
			resp = trend_response_new(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, is_one_way, user_id, all_product, search_id)	
		return TrendResponse(**resp)
	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		raise HTTPException(500, "Internal Server Error.")
