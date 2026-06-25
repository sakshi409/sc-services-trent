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

from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.flights_response import FlightsResponse
from openapi_server.models.post_api_v1_scpx_flights_request import PostApiV1ScpxFlightsRequest


router = APIRouter()


@router.post(
    "/api/v1/scpx/flights/",
    responses={
        200: {"model": FlightsResponse, "description": "OK"},
        401: {"description": "Unauthorized"},
        404: {"description": "Not Found"},
        405: {"description": "Method Not Allowed"},
        422: {"description": "Unprocessable Entity (WebDAV)"},
        429: {"description": "Too Many Requests"},
        500: {"description": "Internal Server Error"},
        502: {"description": "Bad Gateway"},
        503: {"description": "Service Unavailable"},
        504: {"description": "Gateway Timeout"},
    },
    tags=["default"],
    summary="",
    response_model_by_alias=True,
)
async def post_api_v1_scpx_flights(
    origin: str = Query(None, description="Origin airport short code for which you want to search for."),
    destination: str = Query(None, description="Destination airport short code for which you want to search for."),
    departure_date: str = Query(None, description="Date of departure"),
    returned_date: str = Query(None, description="Date of return"),
    search_class: List[str] = Query([&quot;E&quot;], description="Cabin, e.g. E for Economy, B for Business. Refer SearchClassEnum for more details."),
    min_stops: int = Query(0, description="The results will be filtered for the provided minimum number of stops.", ge=0, le=4),
    max_stops: int = Query(None, description="The results will be filtered for the provided maximum number of stops.", ge=0, le=4),
    locale: str = Query(&#39;en-US&#39;, description="Set to the locale for which you want to filter the results. e.g. \&quot;en-US\&quot; for USA."),
    travellers_count: int = Query(None, description="Number of travellers"),
    offer_id: str = Query(None, description="document id of a specific offer"),
    post_api_v1_scpx_flights_request: PostApiV1ScpxFlightsRequest = Body(None, description=""),
) -> FlightsResponse:
    """PremiumX airlines for given searched query parameters."""
    ...
