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
	Request
)
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from fastapi_pagination import Params
from firebase_admin import firestore
import logging

from openapi_server.models.track_request import TrackRequest
from openapi_server.models.search import Search
from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.track_response import TrackResponse
from openapi_server.security_api import get_token_apikey

from datetime import datetime, timezone
from openapi_server.shared.core.search_id import get_search_id, get_app_name
from fastapi_pagination import Page, Params
from sqlalchemy.orm import Session
from openapi_server.shared.models.database import get_db
from openapi_server.shared.models.model_files import ModelCoeff
from sqlalchemy import func
from openapi_server.shared.core.infare_model_scoring import model_version_logic

router = APIRouter()
logger = logging.getLogger(__name__)
db1 = firestore.client()


@router.get(
	"/api/v1/scfi/track/",
	responses={
		200: {"model": List[TrackResponse], "description": "OK"},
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
	tags=["fareIntelligenceTrackDetails"],
	summary="List Fare Intelligence Track Objects",
	response_model_by_alias=True,
)
async def list_fare_intelligence_track(
	params: Params = Depends(),
  	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> List[TrackResponse]:
	"""Lists Fare Intelligence Active Track Objects"""
	try:
		doc_ref = db1.collection("watchlist").where("status", "==", "active").where("type", "==", "APP").where("userId", "==", user_id)
		data = [] 
		docs = doc_ref.stream()
		for doc in docs:
			id = doc.id
			if id:
				data_dict = doc.to_dict()
				try:
					obj = TrackResponse(**{
						"id": id,
						"userId": user_id,
						"status": data_dict["status"],
						"updatedAt": data_dict["updatedAt"],
						"search": data_dict["search"],
						"type": data_dict["type"]
					})
					data.append(obj)
				except ValidationError as e:
					logger.error(f"Internal Server Error {e}")
					return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,content={"detail": "Internal Server Error"},)
			
		return data
	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,content={"detail": "Internal Server Error"},)


@router.post(
	"/api/v1/scfi/track/",
	responses={
		200: {"model": TrackResponse, "description": "OK"},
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
	tags=["fareIntelligenceTrackDetails"],
	summary="List Fare Intelligence Track Objects",
	response_model_by_alias=True,
)
async def post_fare_intelligence_track(
	request: Request,
	req: TrackRequest,
	params: Params = Depends(),
  	user_id: str = Header(),
	db: Session = Depends(get_db),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> TrackResponse:
	"""Create Fare Intelligence Active Track Objects"""
	# create a watchlist document with model schema, status as active and type "API"
	try:
		if req.returned_date == req.departure_date:
			req.returned_date=None

		model_version = model_version_logic(db, req.origin, req.destination, req.model_version)
		app_name = get_app_name(request)
		search_id = get_search_id(req.origin, req.destination, req.departure_date, model_version, req.returned_date, req.search_class, req.aggregate, req.airline, req.include_summary, req.min_stops, req.max_stops, req.locale, db, params, user_id, app_name)

		if req.returned_date == None:
			req.returned_date=req.departure_date
		data = {
							"userId": user_id,
							"status": "active",
							"type": "API",
							"updatedAt": datetime.now(timezone.utc),
							"search": {
							"origin" : req.origin,
							"destination": req.destination,
							"departureDate": datetime.combine(req.departure_date,datetime.min.time()),
							"returnedDate": datetime.combine(req.returned_date,datetime.min.time()),
							"searchClass": req.search_class,
							"aggregate"	: req.aggregate,
							"airline": req.airline,
							"includeSummary": req.include_summary,
							"minStops": req.min_stops,
							"maxStops": req.max_stops,
							"searchId": str(search_id),
							"locale": req.locale,
							"modelVersion": model_version,
							"pagination":{
							"pageNum": req.page,
							"pageSize": req.size,
							}
							
						}
				}
		data = dict(data)
		doc_ref1 = db1.collection("watchlist").where("status", "==", "active").where("userId", "==", user_id).where("search.searchId", "==", str(search_id))
		docs1 = list(doc_ref1.stream())
		print("docs", docs1)
		if not docs1 and len(docs1) == 0:
			doc = db1.collection(u"watchlist").add(data)
			id = doc[1].id
			return TrackResponse(**{
						"id": id,
						"userId": user_id,
						"status": data["status"],
						"updatedAt": data["updatedAt"],
						"search": data["search"],
						"type": data["type"]},)
		else:
			# Document already exists
			print("Document already exists")
			return JSONResponse(content={"detail": "Document already exists"})
		
	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,content={"detail": "Internal Server Error"},)


	# print("post works")
	# return None
	# return TrackResponse()
