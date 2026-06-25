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
from firebase_admin import firestore
import logging

from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.order_request import OrderRequest
from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.security_api import get_token_apikey
import requests, os
from datetime import datetime
from fastapi.responses import JSONResponse

router = APIRouter()
logger = logging.getLogger(__name__)
db = firestore.client()

def get_duffel_key():
    duffel_key = os.getenv("Duffel_API_KEY")
    return duffel_key

url = 'https://api.duffel.com/air/orders'

duffel_key = get_duffel_key()

headers = {
        'Content-Type': 'application/json',
        # 'Accept-Encoding': 'gzip',
        'Duffel-Version': 'v1',
        'Authorization': f'Bearer {duffel_key}',
    }

@router.post(
    "/api/v1/scpx/orders/",
    responses={
        201: {"description": "OK"},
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
    tags=["PremiumXOrders"],
    summary="",
    response_model_by_alias=True,
)
async def post_api_v1_scpx_orders(
    order_request: OrderRequest = Body(None, description=""),
    token_apikey: TokenModel = Security(
        get_token_apikey
    ),
) -> None:
    """PremiumX order for given searched query parameters."""
    try:
        doc_ref = db.collection("orders").document(order_request.order_id)
        doc = doc_ref.get()
        if doc.exists:
            docs = doc.to_dict()
            passengers_list = []
            for passenger in range(len(docs["passengers"])):
                passenger_dict = {}
                date_obj = datetime.fromisoformat(docs["passengers"][passenger]["born_on"].isoformat())
                passenger_dict["born_on"] = str(date_obj.date())
                passenger_dict["title"] = docs["passengers"][passenger]["title"]
                passenger_dict["phone_number"] = docs["passengers"][passenger]["phone_number"]
                passenger_dict["id"] = docs["passengers"][passenger]["id"]
                passenger_dict["given_name"] = docs["passengers"][passenger]["given_name"]
                passenger_dict["gender"] = docs["passengers"][passenger]["gender"]
                passenger_dict["family_name"] = docs["passengers"][passenger]["family_name"]
                passenger_dict["email"] = docs["passengers"][passenger]["email"]
                if docs["selectedOffer"]["passengerIdentityDocumentsRequired"] == True:
                    passenger_dict["identity_documents"] = docs["passengers"][passenger]["identity_documents"]
                passengers_list.append(passenger_dict)
                
            for payment in range(len(docs["payments"])):
                docs["payments"][payment]["amount"] = str(docs["payments"][payment]["amount"])


        else:
            return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail": "Data Not found"},)
        
        data = {
            'data': {
                'passengers': passengers_list,
                'payments': docs["payments"],
                'selected_offers': docs["selected_offers"],
                # 'services': docs["services"]
            },
        }

        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code == 201 and len(response.json()["data"]):
            order_id = response.json()["data"]["id"]
            booking_reference = response.json()["data"]["booking_reference"]
            available_actions_list = []
            for action in range(len(response.json()["data"]["available_actions"])):
                available_actions_list.append(response.json()["data"]["available_actions"][action])

            doc_ref.set({
                        u"duffle_order_id": order_id,
                        u"booking_reference": booking_reference,
                        u"available_actions": available_actions_list,
                        u"status": "completed"
                    }, merge=True)
            
            return JSONResponse(content=response.json(), status_code=response.status_code)
        
        else:
            return JSONResponse(content=response.json(), status_code=response.status_code)

    except Exception as e:
        logger.error(f"Internal Server Error {e}")
        return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,content={"detail": "Internal Server Error"},)





