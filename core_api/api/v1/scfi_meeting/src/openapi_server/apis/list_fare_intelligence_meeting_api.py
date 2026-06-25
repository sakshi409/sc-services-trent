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
from openapi_server.models.meeting_response import MeetingResponse
from openapi_server.models.flight_search_request import FlightSearchRequest
from openapi_server.security_api import get_token_apikey

from sqlalchemy.orm import Session
import logging
from openapi_server.shared.models.database import get_db
from openapi_server.shared.core.meeting_api_logic import meeting_api_response
from fastapi.responses import JSONResponse
from datetime import date

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post(
	"/api/v1/scfi/meeting/",
	responses={
		200: {"model": MeetingResponse, "description": "OK"},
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
	tags=["listFareIntelligencemeeting"],
	summary="List Fare Intelligence meeting",
	response_model_by_alias=True,
)

async def post_api_v1_scfi_meeting(
	request: Request,
	flight_search_request: FlightSearchRequest,
	db: Session = Depends(get_db),
  	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> MeetingResponse:
	"""Helps businesses find the most cost-effective meeting city by simulating real-time airfares for travelers from multiple origins to multiple destinations using airline and cabin preferences."""
	try:
		request_data = flight_search_request.dict()
		request_data['search_class'] = request_data['search_class'].value

		if request_data["departure_date"] < date.today():
			return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Departure date can't be lesser than today."},)
		if len(request_data.get("destination")) == 0:
			return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Destination can't be empty, Please pass atleast one destination."},)
		resp = await meeting_api_response(request_data, db, user_id, request)

		
		return resp
		# return MeetingResponse(**resp)
	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		raise HTTPException(500, "Internal Server Error.")
	
