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


from openapi_server.models.http_authentication_error import HTTPAuthenticationError
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError
from openapi_server.models.http_validation_error import HTTPValidationError
from openapi_server.security_api import get_token_apikey

from openapi_server.models.extra_models import TokenModel  # noqa: F401
from openapi_server.models.flights_response import FlightsResponse
from openapi_server.models.post_api_v1_scpx_flights_request import PostApiV1ScpxFlightsRequest
from dateutil.relativedelta import relativedelta
from openapi_server.models.search_class_enum import SearchClassEnum 
from fastapi.responses import JSONResponse
import logging
from datetime import date
from sqlalchemy.orm import Session
from openapi_server.shared.models.database import get_db
from fastapi_pagination import Page, Params
from firebase_admin import firestore
import requests, os

logger = logging.getLogger(__name__)
router = APIRouter()
db1 = firestore.client()

def get_duffel_key():
    duffel_key = os.getenv("Duffel_API_KEY")
    return duffel_key
    
def binding_response(data, offer_id_list, response, return_date, full_amount):
    if response.status_code == 200 and len(response.json()["data"]):
        
        for offers in response.json()["data"]:
            if len(data) == 3:
                break
            if offers["id"] in offer_id_list:
                continue
            offer_id_list.append(offers["id"])
            flight_dep = []
            flight_ret = []

            total_amount = offers["total_amount"]
            amount_saved = round((float(total_amount) - full_amount),2)
            if amount_saved < 0:
                amount_saved = 0
                
            total_currency = offers["total_currency"]
            offer_id = offers["id"]
            expires_at = offers["expires_at"]
            created_at = offers["created_at"]

            refund_before_departure = {}
            if offers["conditions"]["refund_before_departure"]:
                penalty_currency_ref = offers["conditions"]["refund_before_departure"]["penalty_currency"]
                penalty_amount_ref = offers["conditions"]["refund_before_departure"]["penalty_amount"]
                allowed_ref = offers["conditions"]["refund_before_departure"]["allowed"]
                
                refund_before_departure = {
                    "penaltyCurrencyRef":  penalty_currency_ref,
                    "penaltyAmountRef": penalty_amount_ref,
                    "allowedRef": allowed_ref
                }
                
            change_before_departure = {}
            if offers["conditions"]["change_before_departure"]:
                penalty_currency_ch = offers["conditions"]["change_before_departure"]["penalty_currency"]
                penalty_amount_ch = offers["conditions"]["change_before_departure"]["penalty_amount"]
                allowed_ch = offers["conditions"]["change_before_departure"]["allowed"]

                change_before_departure = {
                    "penaltyCurrencyCh": penalty_currency_ch,
                    "penaltyAmountCh": penalty_amount_ch,
                    "allowedCh": allowed_ch
                }

            conditions = {
                "refund_before_departure": refund_before_departure,
                "change_before_departure": change_before_departure
            }
            
            logo_symbol_url_dep = offers["slices"][0]["segments"][0]["operating_carrier"]["logo_symbol_url"]
            logo_lockup_url_dep = offers["slices"][0]["segments"][0]["operating_carrier"]["logo_lockup_url"]
            travel_time_dep = offers["slices"][0]["duration"]
            carrier_dep = offers["slices"][0]["segments"][0]["operating_carrier"]["iata_code"]
            departure_time_dep = offers["slices"][0]["segments"][0]["departing_at"]
            arrival_time_dep = offers["slices"][0]["segments"][len(offers["slices"][0]["segments"])-1]["arriving_at"]
            
            for segment in offers["slices"][0]["segments"]:
                flight_number_dep = segment["operating_carrier_flight_number"]
                flight_name_dep = None
                if segment["aircraft"] != None:
                    flight_name_dep = segment["aircraft"]["name"]
                if flight_number_dep == None:
                    flight_dep.append({"name": flight_name_dep, "number": carrier_dep})
                else:
                    flight_dep.append({"name": flight_name_dep, "number": carrier_dep + flight_number_dep})

            name_of_stops_dep = []
            for destinations in range(len(offers["slices"][0]["segments"])-1):
                name_of_stops_dep.append(offers["slices"][0]["segments"][destinations]["destination"]["iata_code"])
            no_of_stops_dep = len(offers["slices"][0]["segments"])-1


            departure = {
                "airlineDep": carrier_dep,
                "flightDep": flight_dep,
                "departureTimeDep": departure_time_dep,
                "arrivalTimeDep": arrival_time_dep,
                "noOfStopsDep": no_of_stops_dep,
                "nameOfStopsDep":  name_of_stops_dep,
                "travelTimeDep": travel_time_dep,
                "logoSymbolUrlDep": logo_symbol_url_dep,
                "logoLockupUrlDep": logo_lockup_url_dep,
            }
            passengers = []
            for passenger in offers["passengers"]:
                passenger_dict = {}
                passenger_dict["type"] = passenger["type"]
                passenger_dict["id"] = passenger["id"]
                passenger_dict["givenName"] = passenger["given_name"]
                passenger_dict["familyName"] = passenger["family_name"]
                passenger_dict["age"] = passenger["age"]
                loyalty_programme_accounts = []
                if len(passenger["loyalty_programme_accounts"]):
                    loyalty_dict = {}
                    loyalty_dict["airlineIataCode"] = passenger["loyalty_programme_accounts"]["airline_iata_code"]
                    loyalty_dict["accountNumber"] = passenger["loyalty_programme_accounts"]["account_number"]
                    loyalty_programme_accounts.append(loyalty_dict)
                passenger_dict["loyaltyProgrammeAccounts"] = loyalty_programme_accounts
                passengers.append(passenger_dict)
            
            passenger_identity_documents_required = offers["passenger_identity_documents_required"]

            if return_date:

                logo_symbol_url_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["logo_symbol_url"]
                logo_lockup_url_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["logo_lockup_url"]
                travel_time_ret = offers["slices"][1]["duration"]
                carrier_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["iata_code"]
                departure_time_ret = offers["slices"][1]["segments"][0]["departing_at"]
                arrival_time_ret = offers["slices"][1]["segments"][len(offers["slices"][1]["segments"])-1]["arriving_at"]

                for segment in offers["slices"][1]["segments"]:
                    flight_number_ret = segment["operating_carrier_flight_number"]
                    flight_name_ret = None
                    if segment["aircraft"] != None:
                        flight_name_ret = segment["aircraft"]["name"]
                    if flight_number_ret == None:
                        flight_ret.append({"name": flight_name_ret, "number": carrier_ret})
                    else:
                        flight_ret.append({"name": flight_name_ret, "number": carrier_ret + flight_number_ret})
                
                name_of_stops_ret = []
                for destination in range(len(offers["slices"][1]["segments"])-1):
                    name_of_stops_ret.append(offers["slices"][1]["segments"][destination]["destination"]["iata_code"])
                no_of_stops_ret = len(offers["slices"][1]["segments"])-1

                returned = {
                    "airlineRet": carrier_ret,
                    "flightRet": flight_ret,
                    "departureTimeRet": departure_time_ret,
                    "arrivalTimeRet": arrival_time_ret,
                    "noOfStopsRet": no_of_stops_ret,
                    "nameOfStopsRet": name_of_stops_ret,
                    "travelTimeRet": travel_time_ret,
                    "logoSymbolUrlRet": logo_symbol_url_ret,
                    "logoLockupUrlRet": logo_lockup_url_ret,
                }
                
                data.append({"departure": departure, "returned": returned, "amountSaved": amount_saved, "totalAmount": total_amount, "totalCurrency": total_currency, "id": offer_id, "expiresAt": expires_at, "createdAt": created_at, "conditions": conditions, "passengerIdentityDocumentsRequired": passenger_identity_documents_required})
            
            else:
                data.append({"departure": departure, "amountSaved": amount_saved, "totalAmount": total_amount, "totalCurrency": total_currency, "id": offer_id, "expiresAt": expires_at, "createdAt": created_at, "conditions": conditions, "passengerIdentityDocumentsRequired": passenger_identity_documents_required})
    return data, passengers

search_class_mapping = {
    "E" : "economy",
    "P" : "premium_economy",
    "B" : "business",
    "F" : "first"
}

def flights_response_logic(origin, destination, departure_date, return_date, search_class, passengers, full_amount):       
    search_class = search_class_mapping[search_class[0].value] if search_class[0].value in search_class_mapping else "economy"
    duffel_key = get_duffel_key()
    headers = {
        'Content-Type': 'application/json',
        # 'Accept-Encoding': 'gzip',
        'Duffel-Version': 'v1',
        'Authorization': f'Bearer {duffel_key}',
    }
   
    json_data = {
            'data': {
                'return_offers': 'false',
                'cabin_class': search_class,
                'slices': [
                    {
                        'departure_date': str(departure_date),
                        'destination': destination,
                        'origin': origin,
                    },
                    
                ],
                'passengers': passengers
            },
        }
    if return_date:
        return_data = {
                        'departure_date': str(return_date),
                        'destination': origin,
                        'origin': destination,
                    }
        json_data["data"]["slices"].append(return_data)
    

    data = []
    offer_id_list = []
    
    response = requests.post('https://api.duffel.com/air/offer_requests', headers=headers, json=json_data)
    
    if response.status_code == 201 and len(response.json()["data"]["id"]):
        
        id_s = response.json()["data"]["id"]
        params1 = {'return_available_services': 'false'}
        response1 = requests.get(f'https://api.duffel.com/air/offers?limit=2&offer_request_id={id_s}&sort=total_amount&max_connections=0',headers=headers, params = params1)
        data1, passengers = binding_response(data, offer_id_list, response1, return_date, full_amount)
    
        response2 = requests.get(f'https://api.duffel.com/air/offers?limit=3&offer_request_id={id_s}&sort=total_amount&max_connections=2',headers=headers, params = params1)
        data2, passengers = binding_response(data1, offer_id_list, response2, return_date, full_amount)
        
        resp = {
            "origin": origin,
            "destination": destination,
            "departureDate": departure_date,
            "returnedDate": return_date,
            "items": data2,
            "passengers": passengers
            }
    else:
        resp = []

    return resp


@router.get(
    "/api/v1/scpx/flights/",
    responses={
        200: {"description": "OK"},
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
    tags=["premiumXFlights"],
    summary="SC PremiumX Flights",
    response_model_by_alias=True,
)
async def premium_x_flights(
    token_apikey: TokenModel = Security(
        get_token_apikey
    ),
) -> None:
    """PremiumX airlines for searched query parameters."""
    ...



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
    tags=["premiumXFlights"],
    summary="SC PremiumX Flights",
    response_model_by_alias=True,
)
async def post_api_v1_scpx_flights(
    origin: str = Query(...,alias="origin", description="Origin airport short code for which you want to search for."),
    destination: str = Query(...,alias="destination", description="Destination airport short code for which you want to search for."),
    departure_date: date = Query(...,alias="departureDate", description="Date of departure"),
    return_date: date = Query(None, alias="returnedDate", description="Date of return"),
    search_class: List[SearchClassEnum] = Query(default=[SearchClassEnum.ECONOMY], alias="searchClass", description="Cabin, e.g. E for Economy, B for Business. Refer SearchClassEnum for more details."),
    min_stops: Union[int, None] = Query(default=None, ge=0, le=4, alias="minStops", description="The results will be filtered for the provided minimum number of stops."),
    max_stops: Union[int, None] = Query(default=None, ge=0, le=4,alias="maxStops", description="The results will be filtered for the provided maximum number of stops."),
    locale: str = Query("en-US", alias="locale", description="Set to the locale for which you want to filter the results. e.g. \&quot;en-US\&quot; for USA."),
    travellers_count: int = Query(None, alias="travellersCount", description="Number of travellers"),
    offer_id: str = Query(None, alias="offerId", description="document id of a specific offer"),
    db: Session = Depends(get_db),
    params: Params = Depends(),
      user_id: str = Header(),
    token_apikey: TokenModel = Security(
        get_token_apikey
    ),
    req: PostApiV1ScpxFlightsRequest = Body(None, description="passengers"),
) -> FlightsResponse:
    """PremiumX airlines for given searched query parameters."""
    try:
        ## validations
        if departure_date:
            if departure_date < date.today()+relativedelta(months=+6):
                return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"departure_date should be minimum 6 months ahead of current date."},)
                # raise HTTPException(422, "Departure date should be minimum 6 months ahead of current date.")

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
        
        if offer_id:
            doc_ref = db1.collection("offers").document(offer_id)
            doc = doc_ref.get()
            
            if doc.exists:
                for installment in doc.get("instalmentOptions"):
                    if installment["duration"] == 1:
                        full_amount = installment["amount"]
            else:
                return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail": "Data Not found from offer"},)
        else:
            return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"offer id does not exists."},)
            # raise HTTPException(422, "offer id does not exists.")

        passengers = []
        if req.passengers:
            for passenger in req.passengers:
                for_duffel = {}
                for_duffel["family_name"] = passenger.family_name
                for_duffel["given_name"] = passenger.given_name
                for_duffel["age"] = passenger.age
                passengers.append(for_duffel)

        if travellers_count is None:
            travellers_count = 1

        if len(req.passengers) != travellers_count:
            return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,content={"detail":"traveller count and len of passengers not matching."},)
            # raise HTTPException(422, ""traveller count and len of passengers not matching..")
        
        resp = flights_response_logic(origin, destination, departure_date, return_date, search_class, passengers, full_amount)
        
        if resp == []:
            return JSONResponse(status_code=status.HTTP_404_NOT_FOUND,content={"detail":"Data not found from response"},)
        
        return FlightsResponse(**resp)
    

    except Exception as e:
        logger.error(f"Internal Server Error {e}")
        raise HTTPException(500, "Internal Server Error.")

