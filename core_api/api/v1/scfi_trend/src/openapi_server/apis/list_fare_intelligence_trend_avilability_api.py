# coding: utf-8

from typing import Dict, List, Union # noqa: F401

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
from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.models.trend_availability_response import TrendAvailabilityResponse
from openapi_server.security_api import get_token_apikey

from sqlalchemy.orm import Session
from fastapi_pagination import Page, Params
from datetime import date
import logging
from openapi_server.shared.models.database import get_db
from openapi_server.models.search_class_enum import SearchClassEnum 
from openapi_server.models.aggregate_level_enum import AggregateLevelEnum 
from openapi_server.shared.core.trend_logic import trend_availability_response
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
    "/api/v1/scfi/trend/availability/",
    responses={
        200: {"model": TrendAvailabilityResponse, "description": "OK"},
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
    tags=["listFareIntelligenceTrendAvilability"],
    summary="List Fare Intelligence Trend Availability",
    response_model_by_alias=True,
)
async def list_fare_intelligence_trend_availability(
    request: Request,
    origin: str = Query(...,alias="origin", description="Origin airport short code for which you want to search for."),
    destination: str = Query(...,alias="destination", description="Destination airport short code for which you want to search for."),
    departure_date: date = Query(...,alias="departureDate", description="Date of departure"),
    model_version: float = Query(None,alias="modelVersion", description="The results will be based on provided model version, if not provided it will based on latest version."),
    return_date: date = Query(None, alias="returnedDate", description="Date of return"),
    search_class: List[SearchClassEnum] = Query(default=[SearchClassEnum.ECONOMY], alias="searchClass", description="Cabin, e.g. E for Economy, B for Business. Refer SearchClassEnum for more details."),
    agg_level: AggregateLevelEnum = Query(default=AggregateLevelEnum.AIRLINE,alias="aggregate", description="Prices will be aggregated at market and/or airline level. Please refer AggregateEnum for more details.  "),
    airline: List[str] = Query(None,alias="airline", description="List of airline(short code) for which you want to filter the results."),
    include_summary: bool = Query(False, alias="includeSummary", description="The results will include summary aggregated at market level. Required aggregate is set to \&quot;Airline\&quot;."),
    min_stops: Union[int, None] = Query(default=None, ge=0, le=4, alias="minStops", description="The results will be filtered for the provided minimum number of stops."),
    max_stops: Union[int, None] = Query(default=None, ge=0, le=4,alias="maxStops", description="The results will be filtered for the provided maximum number of stops."),
    re_calculate: bool = Query(False, alias="reCalculate", description="when received as true the API should recalculate and save a new record in score table with same search ID"),
    locale: str = Query("en-US", alias="locale", description="Set to the locale for which you want to filter the results. e.g. \&quot;en-US\&quot; for USA."),
    db: Session = Depends(get_db),
    params: Params = Depends(),
      user_id: str = Header(),
    token_apikey: TokenModel = Security(
        get_token_apikey
    ),
) -> TrendAvailabilityResponse:
    """Fare Intelligence Predictions availability for searched query parameters. Filter the list by passing &#x60;airline&#x60;, &#x60;minStops&#x60; and &#x60;maxStops&#x60;. Paginate the list of Prices returned using the &#x60;page&#x60; and &#x60;size&#x60; query parameters"""
    try:
        ## validations
        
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

        resp = trend_availability_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, request, params, user_id)
        
        return TrendAvailabilityResponse(**resp)
    except Exception as e:
        logger.error(f"Internal Server Error {e}")
        raise HTTPException(500, "Internal Server Error.")