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
from openapi_server.models.cancellation_request import CancellationRequest
from openapi_server.models.cancellation_response import CancellationResponse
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
    "/api/v1/scpx/refunds/",
    responses={
        201: {"model": CancellationResponse, "description": "Created"},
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
    summary="SC PremiumX Request Oder Cancellation",
    response_model_by_alias=True,
)
async def post_api_v1_scpx_refunds(
    cancellation_request: CancellationRequest = Body(None, description=""),
    token_apikey: TokenModel = Security(
        get_token_apikey
    ),
) -> CancellationResponse:
    """PremiumX creating order cancellation for given order id."""
    try:
        data = {
                "data": {
                    "type": "order_cancellations",
                    "order_id": cancellation_request.order_id,
                }
            }
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code == 201 and len(response.json()["data"]["id"]):
            json_data = response.json()["data"]
            resp = {
                  "refundTo": "balance",
                  "refundCurrency": json_data['refund_currency'],
                  "refundAmount": json_data['refund_amount'],
                  "id": json_data['id'],
                  "expiresAt": json_data['expires_at'],
                  "createdAt": json_data['created_at'],
            }
            return CancellationResponse(**resp)
        
        else:
            return response.json()

    except Exception as e:
        logger.error(f"Internal Server Error {e}")
        raise HTTPException(500, "Internal Server Error.")

