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
from openapi_server.models.all_products_response import AllProductsResponse
from openapi_server.security_api import get_token_apikey

from openapi_server.shared.models.infare_request import SearchRequest,ScfiScoreResponse
from openapi_server.shared.models.database import get_db
from sqlalchemy.orm import Session
from datetime import date, datetime
import json
import logging
from openapi_server.shared.core.score_logic import score_response
from openapi_server.shared.core.price_logic import price_response
from openapi_server.shared.core.trend_logic import trend_response
from openapi_server.shared.core.summary_logic import summary_response
from openapi_server.shared.models.infare_request import ScfiAllProductResponse
from openapi_server.shared.core.search_id import get_search_id, get_app_name

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
	"/api/v1/scfi/all_products/{id}",
	responses={
		200: {"model": AllProductsResponse, "description": "OK"},
		401: {"model": HTTPAuthenticationError, "description": "Unauthorized"},
		404: {"description": "Not Found"},
		405: {"description": "Method Not Allowed"},
		422: {"model": HTTPValidationError, "description": "Unprocessable Entity (WebDAV)"},
		429: {"model": HTTPTooManyRequestsError, "description": "Too Many Requests"},
		500: {"description": "Internal Server Error"},
		502: {"description": "Bad Gateway"},
		503: {"description": "Service Unavailable"},
		504: {"description": "Gateway Timeout"},
	},
	tags=["listFareIntelligenceAllProductsById"],
	summary="List Fare Intelligence AllProducts by Id",
	response_model_by_alias=True,
)
async def get_api_v1_scfi_all_products_search_id(
	request: Request,
	id: str = Path(..., description="SearchId"),
	db:Session = Depends(get_db),
	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> AllProductsResponse:
	"""Lists Fare Intelligence AllProducts By Id"""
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

		if is_one_way == 1:
			return_date = None
		
		temp = params.dict()

		columns_response = [ScfiAllProductResponse.search_id.label("search_id"),
						ScfiAllProductResponse.price_response_data.label("price_response_data"),
						ScfiAllProductResponse.score_response_data.label("score_response_data"),
						ScfiAllProductResponse.trend_response_data.label("trend_response_data"),
						ScfiAllProductResponse.summary_response_data.label("summary_response_data")]
		query_response = db.query( *columns_response).filter(
									ScfiAllProductResponse.search_id==search_id)

		query_response = query_response.order_by(ScfiAllProductResponse.created_at.desc())
		search_response = query_response.first()
		if search_response:
			price_resp = json.loads(search_response.price_response_data)
			score_resp = json.loads(search_response.score_response_data)
			trend_resp = json.loads(search_response.trend_response_data)
			summary_resp = json.loads(search_response.summary_response_data)
		else:
			all_product = re_calculate = True
			app_name = get_app_name(request)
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
				"maxStops": min_stops,
				"minStops": max_stops,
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


