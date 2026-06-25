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
)
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from firebase_admin import firestore
import logging

from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.track_response import TrackResponse
from openapi_server.security_api import get_token_apikey

router = APIRouter()
logger = logging.getLogger(__name__)
db = firestore.client()


@router.get(
	"/api/v1/scfi/track/{id}",
	responses={
		200: {"model": TrackResponse, "description": "OK"},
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
	tags=["fareIntelligenceTrackById"],
	summary="List Fare Intelligence Tracks by Id",
	response_model_by_alias=True,
)
async def get_api_v1_scfi_track_search_id(
	id: str = Path(..., description="SearchId"),
	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
) -> TrackResponse:
	"""Lists Fare Intelligence Track Details By Id"""
	try:
		doc_ref = db.collection("watchlist").where("search.searchId", "==", id).where("userId", "==", user_id)
		docs = doc_ref.stream()
		for doc in docs:
			if doc:
				id = doc.id
				data_dict = doc.to_dict()
				if data_dict["userId"] != user_id:
					return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail": "Not found"},)  
				try:
					obj = {
						"id": id,
						"userId": user_id,
						"status": data_dict["status"],
						"updatedAt": data_dict["updatedAt"],
						"search": data_dict["search"],
						"type": data_dict["type"]
					}
				except ValidationError as e:
					logger.error(f"Internal Server Error {e}")
					return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,content={"detail": "Internal Server Error"},)
			else:
				return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail": "Not found"},) 

		return TrackResponse(**obj)

	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,content={"detail": "Internal Server Error"},)

@router.delete(
	"/api/v1/scfi/track/{id}",
	responses={
		204: {"description": "No Content"},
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
	tags=["fareIntelligenceTrackById"],
	summary="Delete Track by Id",
	response_model_by_alias=True,
)


async def delete_api_v1_scfi_track_search_id(
	id: str = Path(..., description="SearchId"),
  	user_id: str = Header(),
	token_apikey: TokenModel = Security(
		get_token_apikey
	),
	

) -> TrackResponse:
	"""Lists Fare Intelligence Track Details By Id"""
	try:
		doc_ref = db.collection("watchlist").where("search.searchId", "==", id).where("userId", "==", user_id).where("status", "==", "active")
		docs = doc_ref.stream()
		for doc in docs:
			id = doc.id
			data_dict = doc.to_dict()
			if data_dict["userId"] != user_id:
				return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail": "Not found"},)
			try:
				doc.reference.update({
						u"status": "archived"
					})
				return JSONResponse(status_code=status.HTTP_200_OK,content={"detail": "Ok"},)
			except Exception as e:
				logger.error(f"Internal Server Error {e}")
				return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,content={"detail": "Internal Server Error"},)
			
		return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail": "Not found"},)

	except Exception as e:
		logger.error(f"Internal Server Error {e}")
		return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,content={"detail": "Internal Server Error"},)

	# update doc status to archived if exists and belongs to user else send back 404
	# print("delete works")
	# return None

