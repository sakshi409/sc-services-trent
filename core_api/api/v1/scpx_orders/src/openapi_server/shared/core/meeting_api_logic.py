from .search_id import get_app_name
import json, hashlib, logging, os, sqlalchemy, httpx, asyncio
from openapi_server.shared.models.meeting_request import ScFlightSearch, ScFlightResponse
from datetime import datetime, timedelta
from urllib.parse import urlparse
from openapi_server.shared.config import column_app_dict
from sqlalchemy.orm import Session
from collections import defaultdict

logger = logging.getLogger(__name__)

CACHE_TIME = int(os.getenv("CACHE_TIME", "6"))
TWAI_URL = os.getenv("TWAI_URL", "http://ws.twai.com/rest/Flights/AirLowFareSearch")
TWAI_API_KEY = os.getenv("TWAI_API_KEY", "SCM2jpRRVAX8kC7d5u55trUgDKkU6xPe")

reverse_search_class_config = {'Y': 'E', 'C': 'B', 'F': 'F', 'W': 'P'}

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

def get_app_name(request):
	url = request.headers.get('origin')
	logger.info(f"url {url}")
	if url == None:
		url = "https://developer.farex.ai"
	parsed_url = urlparse(url)
	host_name = parsed_url.netloc

	# host_name = "customer-sc-qa.firebaseapp"
	project_id = os.getenv("PROJECT")
	# project_id = "seatcash-qa"
	logger.info(f"project id: {project_id}, host name : {host_name}")
	for key, value in column_app_dict[project_id].items():
		if key == host_name:
			return value
	else:
		return "developer"
	
def get_search_id(db: Session, request_data, request_hash, user_id, app_name):
	try:
		raw_request_str = json.dumps(request_data, default=str)
		columns_request = [ScFlightSearch.id.label("id")]
		query_request = db.query(*columns_request).filter(
			ScFlightSearch.request_hash == request_hash,
			ScFlightSearch.user_id == user_id,
			ScFlightSearch.app == app_name
		)

		search_request = query_request.first()

		if search_request is None:
			request_to_add = ScFlightSearch(
				raw_request=raw_request_str,
				request_hash=request_hash,
				created_at=datetime.now(),
				user_id=user_id,
				app=app_name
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

		
async def fetch_flight_data(session, origin, destination, request_data, airlines, non_stop, result_count, traveler_details_by_origin):
	passenger_details = traveler_details_by_origin.get(origin)
	if not passenger_details:
		raise ValueError(f"No passenger details found for origin: {origin}")

	body = {
			"Authentication": {
				"APIKey": TWAI_API_KEY
			},
			"OriginDestinationAry": [
				{
					"DepartureCityCode": origin,
					"ArrivalCityCode": destination,
					"FlightTimestamp": f"{request_data['departure_date']}T00:00:00",
				}
			],
			"Traveller": {
				"NumberOfAdults": passenger_details['adults'],
				"NumberOfChildren": passenger_details['children'],
				"NumberOfInfants": passenger_details['infants'],
				"NumberOfInfantsWithSeat": passenger_details['infants_with_seat']
			},
			"Options": {
				"Cabin": search_class_config[request_data["search_class"]],
				"AirlineList": airlines,
				"NonStop":non_stop,
				"ResultCount": result_count
			}
		}
	try:
		response = await session.post(TWAI_URL, headers=headers, json=body)
		if response.status_code == 200:
			response_json = response.json()
			if type(response_json) is str:
				try:
					response_json = json.loads(response_json)
				except json.JSONDecodeError:
					logger.warning("Response body is a plain string, not valid JSON")
			return {"origin": origin, "destination": destination, "data": response_json}
		else:
			logger.error(f"Failed to get the TWAI data: {response.text}, {origin} -> {destination}")
			return {"origin": origin, "destination": destination, "data": None}
	except Exception as e:
		logger.error(f"Failed fetch for {origin} -> {destination}: {e}")
		return {"origin": origin, "destination": destination, "data": None}

async def get_all_flight_data(request_data, od_pairs, airlines, non_stop, result_count, traveler_details_by_origin):
	async with httpx.AsyncClient(timeout=30, follow_redirects=True) as session:
		tasks = [fetch_flight_data(session, origin, destination, request_data, airlines, non_stop, result_count, traveler_details_by_origin) for origin, destination in od_pairs]
		results = await asyncio.gather(*tasks)
	return results


async def meeting_api_response(request_data, db: Session, user_id, request):
	try:
		app_name = get_app_name(request)
		request_json_str = json.dumps(request_data, sort_keys=True, default=str)
		request_hash = hashlib.sha256(request_json_str.encode('utf-8')).hexdigest()
		search_id = get_search_id(db, request_data, request_hash, user_id, app_name)

		cache_time_period = datetime.utcnow() - timedelta(hours=CACHE_TIME)
		columns_response = [ScFlightResponse.search_id.label("search_id"),
							ScFlightResponse.response_data.label("response_data")]
		query_response = db.query( *columns_response).filter(
									ScFlightResponse.search_id==search_id,
									ScFlightResponse.created_at >= cache_time_period)

		query_response = query_response.order_by(ScFlightResponse.created_at.desc())
		search_response = query_response.first()

		if search_response is None:
			airline_list = request_data["airline_list"]
			airlines = ",".join(airline_list) if airline_list else ""
			result_count = 20
			non_stop = False

			origins = [entry['origin_code'] for entry in request_data['origins_with_passengers']]
			destinations = request_data['destination']
			all_locations = list(set(origins + destinations))
			od_pairs = [(o, d) for o in origins for d in all_locations if o != d]

			traveler_details_by_origin = {item['origin_code']: item['passenger_details'] for item in request_data['origins_with_passengers']}

			results = await get_all_flight_data(request_data, od_pairs, airlines, non_stop, result_count, traveler_details_by_origin)

			errors = []
			lowest_fares = {}
			for entry in results:
				origin = entry.get('origin')
				destination = entry.get('destination')
				itineraries = entry.get('data', {}).get('ItineraryAry', [])

				if not itineraries:
					error = entry.get('data', {}).get('Errors', {})
					error["Description"] = f"{error['Description']} for origin {origin} and destination {destination}"
					errors.append(error)
					continue

				# Find itinerary with lowest GrandTotal
				lowest_itinerary = min(itineraries, key=lambda x: x.get('GrandTotal', float('inf')))

				key = f"{origin}-{destination}"
				lowest_fares[key] = {
					'origin': origin,
					'destination': destination,
					'lowest_itinerary': lowest_itinerary
				}

			# Step 2: Aggregate fares and build the output format
			destination_summary = defaultdict(lambda: {
				"destination": "",
				"lowestTotalFare": 0.0,
				"airlineList": set(),
				"itineraries": []
			})

			for item in lowest_fares.values():
				dest = item['destination']
				itinerary = item['lowest_itinerary']

				# Collect airline codes
				airline_codes = set()
				flights_info = []
				for leg in itinerary.get("LegAry", []):
					for flight in leg.get("FlightAry", []):
						airline_codes.add(flight.get("MarketingCarrier"))
						flights_info.append({
							"origin": flight.get("DepartureAirport"),
							"destination": flight.get("ArrivalAirport"),
							"flightNumber": flight.get("FlightNumber"),
							"marketingCarrierCode": flight.get("MarketingCarrier"),
							"marketingCarrierName": flight.get("MarketingCarrierName", flight.get("MarketingCarrier")),
							"operatingCarrierCode": flight.get("OperatingCarrier"),
							"fareBasisCode": flight.get("FareBasis"),
							"rbdCode": flight.get("RBD"),
							"cabin": reverse_search_class_config[flight.get("Cabin")],
							"equipment": flight.get("Equipment"),
							"arrivalDateTime": flight.get("ArrivalDateTime"),
							"departureDateTime": flight.get("DepartureDateTime"),
							"originAirportName": flight.get("DepartureAirportName"),
							"destinationAirportName": flight.get("ArrivalAirportName"),
							"originTerminal": flight.get("DepartureTerminal"),
							"destinationTerminal": flight.get("ArrivalTerminal")
						})

				# Build itinerary data
				itinerary_data = {
					"flights": flights_info,
					"grandTotal": itinerary.get("GrandTotal"),
					"grandTaxes": itinerary.get("GrandTax"),
					"adultTotal": itinerary.get("AdultTotal"),
					"childTotal": itinerary.get("ChildTotal"),
					"infantTotal": itinerary.get("InfantTotal"),
					"adultTaxes": itinerary.get("AdultTax"),
					"childTaxes": itinerary.get("ChildTax"),
					"infantTaxes": itinerary.get("InfantTax"),
					"currency": itinerary.get("Currency"),
					"validatingCarrier": itinerary.get("ValidatingCarrier"),
					"fareType": itinerary.get("FareType"),
					"adultCount": itinerary.get("AdultCount"),
					"childCount": itinerary.get("ChildCount"),
					"infantCount": itinerary.get("InfantCount")
				}

				dest_data = destination_summary[dest]
				dest_data["destination"] = dest
				dest_data["lowestTotalFare"] += itinerary.get("GrandTotal", 0.0)
				dest_data["airlineList"].update(airline_codes)
				dest_data["itineraries"].append(itinerary_data)

			# Convert airline sets to lists and round totals
			final_output = {
				"results": [],
				"errors": errors
			}
			for summary in destination_summary.values():
				summary["airlineList"] = list(summary["airlineList"])
				summary["lowestTotalFare"] = round(summary["lowestTotalFare"], 2)
				final_output["results"].append(summary)

			temp_serialized=json.dumps(final_output, default=str)
			response_to_save=ScFlightResponse(response_data=temp_serialized,created_at=datetime.now(),user_id=user_id,search_id=search_id, app=app_name)
			db.add(response_to_save)
			db.commit()

		else:
			temp = search_response.response_data
			final_output = json.loads(temp)

		return final_output
	except Exception as e:
            logger.error(f"Error While saving the TWAI data to the table: {e}")
            raise
