import sqlalchemy, json, hashlib, logging, os, requests
from sqlalchemy.orm import Session
from datetime import date, datetime, timedelta
from openapi_server.shared.models.twai_request import ScTwaiResponse, ScTwaiSearchRequest
import numpy as np
import threading, time
logger = logging.getLogger(__name__)

try:
    from openapi_server.shared.models.database import SessionLocal
except ImportError:
    logger.critical("Could not import SessionLocal from openapi_server.shared.models.database. Background thread will fail.")
    SessionLocal = None

# CACHE_TIME = int(os.getenv("CACHE_TIME", "6"))
TWAI_URL = os.getenv("TWAI_URL", "http://ws.twai.com/rest/Flights/AirLowFareSearch")
TWAI_API_KEY = os.getenv("TWAI_API_KEY", "SCM2jpRRVAX8kC7d5u55trUgDKkU6xPe")
RESULTCOUNT = int(os.getenv("RESULT_COUNT", "2000"))

headers = {
	"Content-Type": "application/json",
	"Accept": "application/json"
}

search_class_config ={
	"E": "Y",
	"B": "C",
	"F": "F",
	"P": "W"
}

reverse_search_class_config = {'Y': 'E', 'C': 'B', 'F': 'F', 'W': 'P'}

def get_search_id(db: Session, request_data, request_hash):
	try:
		raw_request_str = json.dumps(request_data, default=str)
		columns_request = [ScTwaiSearchRequest.id.label("id")]
		query_request = db.query(*columns_request).filter(
			ScTwaiSearchRequest.request_hash == request_hash
		)

		search_request = query_request.first()

		if search_request is None:
			request_to_add = ScTwaiSearchRequest(
				raw_request=raw_request_str,
				request_hash=request_hash,
				created_at=datetime.now()
			)
			db.add(request_to_add)
			db.commit()
			search_id = request_to_add.id
		else:
			search_id = search_request.id

		return search_id

	except sqlalchemy.exc.IntegrityError as e:
		db.rollback()
		logger.error(f"Integrity error: {e}")
		raise

def _refresh_cache_in_background(request_data: dict, search_id: int):
    """
    Performs the TWAI API call and saves the new response in a background thread.
    Uses its own database session.
    """
    if not SessionLocal:
        logger.error(f"Background refresh failed for search_id: {search_id}. SessionLocal is not available.")
        return

    logger.info(f"Background cache refresh started for search_id: {search_id}")
    db: Session = SessionLocal()
    
    try:
        response = requests.post(TWAI_URL, headers=headers, json=request_data)
        response_json = None
        
        if response.status_code == 200:
            response_json = response.json()
            if type(response_json) is str:
                try:
                    response_json = json.loads(response_json)
                except json.JSONDecodeError:
                    logger.warning(f"Background refresh: Response body is a plain string, not valid JSON for search_id: {search_id}")
        else:
            logger.error(f"Background refresh: Failed to get TWAI data for search_id: {search_id}: {response.text}")
            return

        response_to_save = ScTwaiResponse(
            response_data=response_json, 
            created_at=datetime.utcnow(), 
            search_id=search_id
        )
        db.add(response_to_save)
        db.commit()
        logger.info(f"Background cache refresh: ADDED new record for search_id: {search_id}")
        
    except Exception as e:
        logger.error(f"Background cache refresh failed for search_id: {search_id}. Error: {e}")
        db.rollback()
    finally:
        db.close()

def sc_twai_response(db, origin, destination, departure_date, return_date, cabin, airline_list, non_stop, agg_level):
    origin_destination_ary = [
            {
                "DepartureCityCode": origin,
                "ArrivalCityCode": destination,
                "FlightTimestamp": f"{departure_date}T00:00:00",
            }
        ]

    if return_date:
        origin_destination_ary.append(
            {
                "DepartureCityCode": destination,
                "ArrivalCityCode": origin,
                "FlightTimestamp": f"{return_date}T00:00:00",
            }
        )

    try:
        request_data = {
            "Authentication": {
                "APIKey": TWAI_API_KEY
            },
            "OriginDestinationAry": origin_destination_ary,
            "Traveller": {
                "NumberOfAdults": 1
            },
            "Options": {
                "cabin": search_class_config[cabin],
                "AirlineList": "",
                "NonStop":non_stop,
                "ResultCount": RESULTCOUNT
            }
        }

        request_json_str = json.dumps(request_data, sort_keys=True, default=str)
        request_hash = hashlib.sha256(request_json_str.encode('utf-8')).hexdigest()

        search_id = get_search_id(db, request_data, request_hash)

        try:
            days_to_departure = (departure_date - date.today()).days
        except Exception as e:
            logger.warning(f"Could not calculate days_to_departure: {e}. Defaulting to synchronous fetch.")
            days_to_departure = 99

        columns_response = [ScTwaiResponse.search_id.label("search_id"),
                        ScTwaiResponse.response_data.label("response_data")]
        query_response = db.query( *columns_response).filter(
                                    ScTwaiResponse.search_id==search_id)

        query_response = query_response.order_by(ScTwaiResponse.created_at.desc())
        search_response = query_response.first()

        response_json = None

        if search_response and days_to_departure <= 30:
            logger.info(f"Serving from cache for search_id: {search_id} (departure in {days_to_departure} days)")
            response_json = search_response.response_data
            
            # logger.info(f"+++ MAIN THREAD ({search_id}): Starting background refresh thread at {datetime.now()} +++")
            refresh_thread = threading.Thread(
                target=_refresh_cache_in_background, 
                args=(request_data, search_id)
            )
            refresh_thread.start()
            # logger.info(f"+++ MAIN THREAD ({search_id}): Continuing execution AT ONCE at {datetime.now()} +++")
        
        elif search_response and days_to_departure > 30:
            logger.info(f"Serving from cache for search_id: {search_id} (departure in {days_to_departure} days)")
            response_json = search_response.response_data

        else:
            response = requests.post(TWAI_URL, headers=headers, json=request_data)
            if response.status_code == 200:
                response_json = response.json()
                if type(response_json) is str:
                    try:
                        response_json = json.loads(response_json)
                    except json.JSONDecodeError:
                        logger.warning("Response body is a plain string, not valid JSON")
            else:
                logger.error(f"Failed to get the TWAI data: {response.text}")

            response_to_save = ScTwaiResponse(
                response_data=response_json, 
                created_at=datetime.utcnow(), 
                search_id=search_id
            )
            db.add(response_to_save)
            db.commit()

        if response_json is None:
            logger.error(f"TWAI response is None despite 200 OK. Response: {response.text}")
            return {"items": {cabin: []}}
        
        result = {"items": {}}
        if response_json and response_json.get("ItineraryAry"):
            airline_prices = {}
            for offer in response_json["ItineraryAry"]:
                carrier_code = offer.get("ValidatingCarrier")
                if offer.get("LegAry") and offer["LegAry"][0].get("FlightAry"):
                    travel_class = offer["LegAry"][0]["FlightAry"][0].get("Cabin")
                    price = float(offer.get("GrandTotal", 0))
                    currency = offer.get("Currency")

                    if travel_class == search_class_config.get(cabin):
                        key = (carrier_code, travel_class)
                        if key not in airline_prices and currency == "USD":
                            airline_prices[key] = []
                        airline_prices[key].append(price)

            airline_stats = []
            current_date = datetime.now().strftime("%Y-%m-%d")
            for (carrier, cabin_class), prices in airline_prices.items():
                airline_stats.append({
                    "airline": carrier,
                    "aggregate": agg_level,
                    "currency": currency,
                    "high": float(np.max(prices)),
                    "low": float(np.min(prices)),
                    "median": float(np.average(prices)),
                    "searchClass": reverse_search_class_config.get(cabin_class),
                    "updated": current_date
                })

            result["items"][cabin] = airline_stats
        else:
            result["items"][cabin] = []
        
        final_response_data = {"items": {}}
        if(airline_list and len(airline_list)>0):
            airlines_data = []
            for airline_data in result["items"].get(cabin, []):
                if airline_data["airline"] in airline_list:
                    airlines_data.append(airline_data)
            final_response_data["items"][cabin] = airlines_data
            return final_response_data
        
        return result
    except requests.RequestException as e:
        logger.error(f"TWAI Request error: {e}")
        raise
