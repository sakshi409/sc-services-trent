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

from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.popular_destinations_response import PopularDestinationsResponse
from openapi_server.security_api import get_token_apikey

from sqlalchemy.orm import Session
import logging
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.model_files import ModelCoeff
from openapi_server.shared.models.database import get_db
from openapi_server.models.search_class_enum import SearchClassEnum
from fastapi.responses import JSONResponse
from datetime import date
from sqlalchemy import func, desc
from sqlalchemy.sql import text

logger = logging.getLogger(__name__)
router = APIRouter()


# def popular_destinations_infare(db,origin,search_class):

#     selected_column = [InfarePrice.destination.label("destination")]
#     query1 = db.query( *selected_column).filter(InfarePrice.origin ==origin,
#                                                 InfarePrice.search_class.in_(search_class),
#                                                 InfarePrice.currency == "USD",)

#     query1 = query1.group_by(InfarePrice.search_class)
#     query1 = query1.group_by(InfarePrice.destination).first()
#     query1 = query1[0]
#     # airline_list = [i["destination"] for i in query1]
#     return query1

def popular_destinations_model_dearture(db,origin,search_class, departure_date, is_one_way):
    selected_column = [ModelCoeff.destination.label("destination"),func.count(ModelCoeff.destination)]
    query1 = db.query( *selected_column).outerjoin(InfarePrice, (InfarePrice.origin == ModelCoeff.origin) & (InfarePrice.carrier==ModelCoeff.carrier) & (InfarePrice.search_class == ModelCoeff.search_class) & (InfarePrice.currency == ModelCoeff.currency) & (InfarePrice.destination == ModelCoeff.destination) & (InfarePrice.is_one_way == ModelCoeff.is_one_way), isouter=True)
    query1 = query1.filter(ModelCoeff.origin ==origin,
                           InfarePrice.outbound_departure_date == departure_date,
                           ModelCoeff.is_deleted == False,
                           ModelCoeff.currency == "USD",
                           ModelCoeff.search_class.in_(search_class),
                           ModelCoeff.is_one_way == is_one_way,)
                                                    
    query1 = query1.group_by(ModelCoeff.destination)                    
    query1 = query1.group_by(ModelCoeff.search_class)
    query1 = query1.order_by(desc(text("count_1"))).limit(10)
    
    popular_destinations_list = [i["destination"] for i in query1]
    return popular_destinations_list

def popular_destinations_model(db,origin,search_class):
    selected_column = [ModelCoeff.destination.label("destination"), func.count(ModelCoeff.destination)]
    query1 = db.query( *selected_column).filter(ModelCoeff.origin ==origin,
                                                ModelCoeff.search_class.in_(search_class),
                                                ModelCoeff.currency == "USD",)

    query1 = query1.group_by(ModelCoeff.destination)                                         
    query1 = query1.group_by(ModelCoeff.search_class)
    query1 = query1.order_by(desc(text("count_1"))).limit(10)
    popular_destinations_list = [i["destination"] for i in query1]
  
    return popular_destinations_list
    

@router.get(
    "/api/v1/scfi/popular_destinations/",
    responses={
        200: {"model": PopularDestinationsResponse, "description": "OK"},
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
    tags=["listFareIntelligencePopularDestinations"],
    summary="List Fare Intelligence Popular Destinations",
    response_model_by_alias=True,
)
async def list_fare_intelligence_popular_destinations(
    origin: str = Query(...,alias="origin", description="Origin airport short code for which you want to search for."),
    search_class: List[SearchClassEnum] = Query(default=[SearchClassEnum.ECONOMY], alias="searchClass", description="Cabin, e.g. E for Economy, B for Business. Refer SearchClassEnum for more details."),
    departure_date: date = Query(None,alias="departureDate", description="Date of departure"),
    return_date: date = Query(None, alias="returnedDate", description="Date of return"),
    db:Session = Depends(get_db),
    token_apikey: TokenModel = Security(
        get_token_apikey
    ),
) -> PopularDestinationsResponse:
    """Lists Fare Intelligence destination for searched origin."""
    try:
        ## validations
        
        if return_date:
            if return_date < departure_date:
                return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"Return date can't be lesser than Departure date."},)
                # raise HTTPException(422, "Return date can't be lesser than Departure date.")
        origin = origin.upper()
        is_one_way=0
        if return_date == None:
           is_one_way = 1
        # destination_infare = popular_destinations_infare(db,origin,search_class)
        
        if departure_date == None:
            destinations = popular_destinations_model(db,origin,search_class)
        else:
            destinations = popular_destinations_model_dearture(db,origin,search_class, departure_date, is_one_way)

        resp = {
            "destinations":destinations
        }
        # if list_infare and list_model:
        #     destinations = list(set(list_infare)&set(list_model))
        
        return PopularDestinationsResponse(**resp)
        
        
    except Exception as e:
        logger.error(f"Internal Server Error {e}")
        raise HTTPException(500, "Internal Server Error.")
