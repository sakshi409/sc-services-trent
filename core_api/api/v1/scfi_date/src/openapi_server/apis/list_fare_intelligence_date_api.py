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
from openapi_server.models.date_response import DateResponse
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.security_api import get_token_apikey

from sqlalchemy.orm import Session
from fastapi_pagination import Page, Params
from fastapi_pagination.ext.sqlalchemy import paginate
import logging
import sqlalchemy
from sqlalchemy import func
import json
from datetime import date, datetime
import pandas as pd
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.infare_request import SearchRequest,ScfiPriceResponse
from openapi_server.shared.models.database import get_db
from openapi_server.shared.core.airline_list_function import fetch_airline_list, airline_list_intersection
from openapi_server.models.search_class_enum import SearchClassEnum 
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)
router = APIRouter()

def get_query(db: Session, origin, destination, search_class, departure_date):

	if departure_date:
		selected_columns = [
			sqlalchemy.sql.expression.bindparam("departureDate", departure_date),
			InfarePrice.inbound_departure_date.label("returnedDate")
		]
		query = db.query( *selected_columns).filter( 
			InfarePrice.origin == origin,
			InfarePrice.destination == destination,
			InfarePrice.search_class.in_(search_class),
			InfarePrice.currency == "USD",
			InfarePrice.outbound_departure_date == departure_date, 
			InfarePrice.is_one_way == 0
		).order_by(InfarePrice.inbound_departure_date).distinct()

	else:
		selected_columns = [
			InfarePrice.outbound_departure_date.label("departureDate"),
		]
		query = db.query( *selected_columns).filter( 
			InfarePrice.origin == origin,
			InfarePrice.destination == destination,
			InfarePrice.search_class.in_(search_class),
			InfarePrice.currency == "USD",
			InfarePrice.is_one_way == 1
		).order_by(InfarePrice.outbound_departure_date).distinct()


	departureDate = []
	returnedDate = []
	for i in query:
		departureDate.append(i[0])
		if departure_date:
			returnedDate.append(i[1])

	resp = {
		"departureDates": departureDate,
		"returnedDates": returnedDate,
		}
	return resp

@router.get(
    "/api/v1/scfi/date/",
    responses={
        200: {"model": DateResponse, "description": "OK"},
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
    tags=["listFareIntelligenceDate"],
    summary="List Fare Intelligence Date",
    response_model_by_alias=True,
)
async def list_fare_intelligence_date(
    origin: str = Query(...,alias="origin", description="Origin airport short code for which you want to search for."),
	destination: str = Query(...,alias="destination", description="Destination airport short code for which you want to search for."),
	departure_date: Union[date, None] = Query(default=None, alias="departureDate", description="Date of departure"),
	search_class: List[SearchClassEnum] = Query(default=[SearchClassEnum.ECONOMY], alias="searchClass", description="Cabin, e.g. E for Economy, B for Business. Refer SearchClassEnum for more details."),
	db:Session = Depends(get_db),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> DateResponse:
	"""Lists Fare Intelligence Departure &amp; return dates for searched query parameters."""
	try:
		origin = origin.upper()
		destination = destination.upper()

		if origin == destination:
			return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Origin and destination can't be same."},)

		resp = get_query(db, origin, destination, search_class, departure_date)
		return DateResponse(**resp) 
	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		raise HTTPException(500, "Internal Server Error.")





