import os
import requests
from openapi_server.shared.core.offers_response import offers_response

search_class_mapping = {
    "E" : "economy",
    "P" : "premium_economy",
    "B" : "business",
    "F" : "first"
}

def flights_response(origin, destination, departure_date, return_date, search_class, travellers_count, locale, min_stops, max_stops, passengers, user_id, db, params, full_amount):       
    search_class = search_class_mapping[search_class[0].value] if search_class[0].value in search_class_mapping else "economy"

    headers = {
        'Content-Type': 'application/json',
        # 'Accept-Encoding': 'gzip',
        'Duffel-Version': 'v1',
        'Authorization': f"Bearer {os.getenv('DUFFEL_API_KEY')}",
    }
   
    json_data = {
            'data': {
                'return_offers': 'true',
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
        params1 = {'return_available_services': 'true'}
        response2 = requests.get(f'https://api.duffel.com/air/offers?limit=2&offer_request_id={id_s}&sort=total_amount&max_connections=0',headers=headers, params = params1)
        if response2.status_code == 200 and len(response2.json()["data"]):
    
            for offers in response2.json()["data"]:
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
                    flight_name_dep = segment["aircraft"]["name"]
                    if flight_number_dep == None:
                        flight_dep.append({"name": flight_name_dep, "number": carrier_dep})
                    else:
                        flight_dep.append({"name": flight_name_dep, "number": carrier_dep + flight_number_dep})

                name_of_stops_dep = []
                for destination in range(len(offers["slices"][0]["segments"])-1):
                    name_of_stops_dep.append(offers["slices"][0]["segments"][destination]["destination"]["iata_code"])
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

                if return_date:

                    logo_symbol_url_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["logo_symbol_url"]
                    logo_lockup_url_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["logo_lockup_url"]
                    travel_time_ret = offers["slices"][1]["duration"]
                    carrier_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["iata_code"]
                    departure_time_ret = offers["slices"][1]["segments"][0]["departing_at"]
                    arrival_time_ret = offers["slices"][1]["segments"][len(offers["slices"][1]["segments"])-1]["arriving_at"]

                    for segment in offers["slices"][1]["segments"]:
                        flight_number_ret = segment["operating_carrier_flight_number"]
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
                    data.append({"departure": departure, "returned": returned, "amountSaved": amount_saved, "totalAmount": total_amount, "totalCurrency": total_currency, "id": offer_id, "expiresAt": expires_at, "createdAt": created_at, "conditions": conditions})
                
                else:
                    data.append({"departure": departure, "amountSaved": amount_saved, "totalAmount": total_amount, "totalCurrency": total_currency, "id": offer_id, "expiresAt": expires_at, "createdAt": created_at, "conditions": conditions})
            
    response3 = requests.post('https://api.duffel.com/air/offer_requests', headers=headers, json=json_data)
    if response3.status_code == 201 and len(response3.json()["data"]["id"]):
        id_s = response3.json()["data"]["id"]
        params1 = {'return_available_services': 'true'}
        response4 = requests.get(f'https://api.duffel.com/air/offers?limit=3&offer_request_id={id_s}&sort=total_amount&max_connections=2',headers=headers, params = params1)
        if response4.status_code == 200 and len(response4.json()["data"]):
    
            for offers in response4.json()["data"]:
                if len(data) == 3:
                    break
                if offers["id"] in offer_id_list:
                    continue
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

                if return_date:

                    logo_symbol_url_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["logo_symbol_url"]
                    logo_lockup_url_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["logo_lockup_url"]
                    travel_time_ret = offers["slices"][1]["duration"]
                    carrier_ret = offers["slices"][1]["segments"][0]["operating_carrier"]["iata_code"]
                    departure_time_ret = offers["slices"][1]["segments"][0]["departing_at"]
                    arrival_time_ret = offers["slices"][1]["segments"][len(offers["slices"][1]["segments"])-1]["arriving_at"]

                    for segment in offers["slices"][1]["segments"]:
                        flight_number_ret = segment["operating_carrier_flight_number"]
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
                    
                    data.append({"departure": departure, "returned": returned, "amountSaved": amount_saved, "totalAmount": total_amount, "totalCurrency": total_currency, "id": offer_id, "expiresAt": expires_at, "createdAt": created_at, "conditions": conditions})
                
                else:
                    data.append({"departure": departure, "amountSaved": amount_saved, "totalAmount": total_amount, "totalCurrency": total_currency, "id": offer_id, "expiresAt": expires_at, "createdAt": created_at, "conditions": conditions})
            
        resp = {
            "origin": origin,
            "destination": destination,
            "departureDate": departure_date,
            "returnedDate": return_date,
            "items": data,
            "passengers": passengers
            }
    else:
        resp = []

    return resp