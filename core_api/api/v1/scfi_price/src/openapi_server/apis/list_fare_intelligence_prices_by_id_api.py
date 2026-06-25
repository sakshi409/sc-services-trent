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
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.price_response import PriceResponse
from openapi_server.security_api import get_token_apikey

from openapi_server.shared.models.infare_request import SearchRequest,ScfiPriceResponse
from openapi_server.shared.models.database import get_db
from sqlalchemy.orm import Session
from datetime import date, datetime
import json
import logging
from openapi_server.shared.core.price_logic import price_response, price_response_new

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
	"/api/v1/scfi/price/{id}",
	responses={
		200: {"model": PriceResponse, "description": "OK"},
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
	tags=["listFareIntelligencePricesById"],
	summary="List Fare Intelligence Prices by Id",
	response_model_by_alias=True,
)
async def get_api_v1_scfi_price_search_id(
	request:  Request,
	id: str = Path(..., description="SearchId"),
	re_calculate: bool = Query(False, alias="reCalculate", description="when received as true the API should recalculate and save a new record in score table with same search ID"),
	db:Session = Depends(get_db),
	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> PriceResponse:
	"""Lists Fare Intelligence Prices By Id"""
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
		include_summary = response_search[15]

		all_product = False
		if is_one_way == 1:
			return_date = None

		if re_calculate == True:
			resp = price_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)	
		else:
			resp = price_response_new(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id, all_product, search_id)
		return PriceResponse(**resp)
	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		raise HTTPException(500, "Internal Server Error.")
