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
    HTTPException
)
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.confirm_request import ConfirmRequest
from openapi_server.models.confirm_response import ConfirmResponse
from openapi_server.security_api import get_token_apikey
import requests
import logging, os

def get_duffel_key():
    duffel_key = os.getenv("Duffel_API_KEY")
    return duffel_key

duffel_key = get_duffel_key()

headers = {
        'Content-Type': 'application/json',
        # 'Accept-Encoding': 'gzip',
        'Duffel-Version': 'v1',
        'Authorization': f'Bearer {duffel_key}',
    }

url = 'https://api.duffel.com/air/order_cancellations'
url2 = 'actions/confirm'

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/api/v1/scpx/refunds/{id}",
    responses={
        201: {"model": ConfirmResponse, "description": "Created"},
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
    tags=["premiumXRefunds"],
    summary="SC PremiumX Confirm Oder Cancellation",
    response_model_by_alias=True,
)
async def post_api_v1_scpx_refunds_id(
    confirm_request: ConfirmRequest = Body(None, description=""),
    token_apikey: TokenModel = Security(
        get_token_apikey
    ),
) -> ConfirmResponse:
    """PremiumX confirming order cancellation for given order id."""
    try:
        id = confirm_request.id
        response = requests.post(f'{url}/{id}/{url2}', headers=headers)
        if response.status_code ==200 and len(response.json()["data"]["id"]):
            json_data1 = response.json()["data"]
            resp = {
                "id": json_data1["id"],
                "confirmedAt": json_data1["confirmed_at"],
            }
            return ConfirmResponse(**resp)
        
        else:
            return response.json()
    except Exception as e:
        logger.error(f"Internal Server Error {e}")
        raise HTTPException(500, "Internal Server Error.")