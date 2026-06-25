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
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.offers_response import OffersResponse
from openapi_server.security_api import get_token_apikey

from dateutil.relativedelta import relativedelta
from openapi_server.models.search_class_enum import SearchClassEnum 
from fastapi.responses import JSONResponse
import logging
from datetime import date
from openapi_server.shared.core.offers_response import offers_response
from sqlalchemy.orm import Session
from openapi_server.shared.models.database import get_db
from fastapi_pagination import Page, Params
from openapi_server.shared.config import settings
from google.oauth2 import service_account
import google.auth.transport.requests
import requests
import json



logger = logging.getLogger(__name__)
router = APIRouter()
organization = f"organizations/{settings.PROJECT_ID}"
scopes = ['https://www.googleapis.com/auth/cloud-platform']

credentials = service_account.Credentials.from_service_account_file("service_account/key.json", scopes=scopes)
# credentials, your_project_id = google.auth.default(scopes=scopes)

def fetch_remote_config():
	try:
		if not credentials.valid:
			auth_req = google.auth.transport.requests.Request()
			credentials.refresh(auth_req)
	except Exception as e:
		logger.error(f"Error while getting google creds {e}")
		raise HTTPException(500, "Internal Server Error.")
	

	url = f'https://firebaseremoteconfig.googleapis.com/v1/projects/{settings.PROJECT_ID}/remoteConfig'

	headers = {
		'Authorization': f'Bearer {credentials.token}',
		'Content-Type': 'application/json',
	}

	r = requests.get(url, headers=headers)
	return r.json()["parameters"]

@router.get(
	"/api/v1/scpx/offers/",
	responses={
		200: {"model": OffersResponse, "description": "OK"},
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
	tags=["PremiumXOffers"],
	summary="SC PremiumX Offers",
	response_model_by_alias=True,
)
async def premium_x_offers(
	origin: str = Query(...,alias="origin", description="Origin airport short code for which you want to search for."),
	destination: str = Query(...,alias="destination", description="Destination airport short code for which you want to search for."),
	departure_date: date = Query(...,alias="departureDate", description="Date of departure"),
	return_date: date = Query(None, alias="returnedDate", description="Date of return"),
	search_class: List[SearchClassEnum] = Query(default=[SearchClassEnum.ECONOMY], alias="searchClass", description="Cabin, e.g. E for Economy, B for Business. Refer SearchClassEnum for more details."),
	min_stops: Union[int, None] = Query(default=None, ge=0, le=4, alias="minStops", description="The results will be filtered for the provided minimum number of stops."),
	max_stops: Union[int, None] = Query(default=None, ge=0, le=4,alias="maxStops", description="The results will be filtered for the provided maximum number of stops."),
	locale: str = Query("en-US", alias="locale", description="Set to the locale for which you want to filter the results. e.g. \&quot;en-US\&quot; for USA."),
	travellers_count: int = Query(None, alias="travellersCount", description="Number of travellers"),
	db: Session = Depends(get_db),
	params: Params = Depends(),
  	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> OffersResponse:
	"""PremiumX Trip details and payment plans for searched query parameters."""
	try:
		data = fetch_remote_config()
	except Exception as e:
		logger.error(f"Something went wrong when fetching details from remote config {e}")
		raise HTTPException(500, "Internal Server Error.")
	

	try:
		## validations
		
		if departure_date:
			if departure_date < date.today()+relativedelta(months=+6):
				return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"departure_date should be minimum 6 months ahead of current date."},)
				# raise HTTPException(422, "Rdeparture_date should be minimum 6 months ahead of current date.")

		if return_date:
			if return_date < departure_date:
				return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Return date can't be lesser than Departure date."},)
				# raise HTTPException(422, "Return date can't be lesser than Departure date.")

		if min_stops != None and max_stops != None:
			if max_stops < min_stops:
				return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Max stops can't be lesser than min stops"},)
				# raise HTTPException(422, "Max stops can't be lesser than min stops")

		origin = origin.upper()
		destination = destination.upper()
		if origin == destination:
			return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Origin and destination can't be same."},)
			# raise HTTPException(422, "Origin and destination can't be same.")
		
		
		resp = offers_response(origin, destination, departure_date, return_date, search_class, min_stops, max_stops, locale, db, params, user_id, travellers_count, settings.PROJECT_ID, data, HTTPException, logger)
		if resp == []:
			return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail":"Data not found"},)
		
		return OffersResponse(**resp)

	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		raise HTTPException(500, "Internal Server Error.")