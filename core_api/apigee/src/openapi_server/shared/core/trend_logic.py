from fastapi_pagination.ext.sqlalchemy import paginate
from .search_id import get_search_id
import sqlalchemy
from sqlalchemy import func, union_all
from sqlalchemy.orm import Session
import json
import enum
from datetime import date, datetime, timedelta
from openapi_server.shared.models.model_files import ModelCoeff, SeasonDefinition
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.infare_request import SearchRequest,ScfiTrendResponse
from openapi_server.shared.core.infare_model_scoring import data_scoring, model_version_logic, stops_list_func
from openapi_server.shared.core.airline_list_function import fetch_airline_list, airline_list_intersection
from openapi_server.models.search_class_enum import SearchClassEnum 
from openapi_server.models.aggregate_level_enum import AggregateLevelEnum 
from openapi_server.shared.core.prediction_adjustment_logic import prediction_adjustment_response, get_all_prices, get_model_coefficients
import random, sys
from dateutil.relativedelta import relativedelta
import numpy as np


# Calculate the slope
def calculate_slope(y):
    n = len(y)
    mean_x = sum(range(n)) / n
    mean_y = sum(y) / n
    numerator = sum((i - mean_x) * (y[i] - mean_y) for i in range(n))
    denominator = sum((i - mean_x) ** 2 for i in range(n))
    slope = numerator / denominator
    return slope

# Calculate the volatility index
def calculate_volatility_index(y):
    n = len(y)
    differences = [y[i + 1] - y[i] for i in range(n - 1)]
    volatility_index = sum(abs(diff) for diff in differences) / (n - 1)
    return volatility_index


def trendline(data, lowest_price, buy_date):
	slope = calculate_slope(data)
	volatility_index = calculate_volatility_index(data)
	volatility_threshold = 25
	if lowest_price == data[0]:
		trend_dir = "asc"
	elif volatility_index > volatility_threshold:
		trend_dir = "flat"
	elif slope <= 0:
		trend_dir = "desc"
	else:
		trend_dir = "asc"

	if trend_dir == 'asc' and buy_date != date.today():
		trend_dir = "desc"

	print(f"slope: {slope}, volatility_index: {volatility_index}, trend_dir: {trend_dir}")
	return trend_dir

score_levels = ["high", "low", "risky"]
airline_choices = ["emirates", "qatar", "united", "virgin", "frontier", "eastern"]
cabin_classes = ["economy", "business", "first", "economy_plus"]

def stops_list_func(min_stops, max_stops):
	integer_array = []
	if min_stops == max_stops:
		integer_array.append(max_stops)
	elif min_stops!= None and max_stops == None:
		for stop in range(min_stops, 4):
			integer_array.append(stop)
	elif min_stops == None and max_stops != None:
		for stop in range(0, max_stops+1):
			integer_array.append(stop)
	else:
		for stop in range(min_stops, max_stops+1):
			integer_array.append(stop)
	return integer_array

def get_query(db: Session, agg_level, origin, destination, departure_date, search_class, airline, min_stops, max_stops):
	selected_columns = [
		# sqlalchemy.sql.expression.bindparam("updated_at", date.today()), 
		InfarePrice.search_class.label("cabin"),
		sqlalchemy.sql.expression.bindparam("agg_level", agg_level),
		InfarePrice.currency, 
		InfarePrice.outbound_DTD,
		# func.max(InfarePrice.observation_date).label("updated_at"),
		func.max(InfarePrice.price_max).label("prediction_max"), 
		func.min(InfarePrice.price_avg).label("prediction_avg"), 
		func.avg(InfarePrice.price_min).label("prediction_min")
	]

	if agg_level == "airline":
		selected_columns.append(
			InfarePrice.carrier.label("airline")	
		)
	else:
		selected_columns.append(
			sqlalchemy.sql.expression.bindparam("airline", None), 
		)

	query = db.query( *selected_columns).filter( 
			InfarePrice.origin == origin,
			InfarePrice.destination == destination,
			InfarePrice.outbound_departure_date == departure_date,
			InfarePrice.currency == "USD",
		)

	query = query.filter(InfarePrice.search_class.in_(search_class))

	if airline:
		query = query.filter(InfarePrice.carrier.in_(airline)) 

	if min_stops != None or max_stops != None:
		integer_array = stops_list_func(min_stops, max_stops)
		query = query.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))

	if agg_level == "airline":
		query = query.group_by(InfarePrice.carrier)

	query = query.group_by(InfarePrice.search_class)
	# query = query.group_by(InfarePrice.currency)
	query = query.group_by(InfarePrice.outbound_DTD)
	return query

def aggregate_func(db, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops):
	selected_columns = [
			InfarePrice.carrier.label("airline")
			]

	query1 = db.query( *selected_columns).filter( 
			InfarePrice.origin == origin,  
			InfarePrice.destination == destination,
			InfarePrice.outbound_departure_date == departure_date,
			InfarePrice.currency == "USD",
			InfarePrice.is_one_way == 1,
		)

	query1 = query1.filter(InfarePrice.search_class.in_(search_class))

	if airline:
		query1 = query1.filter(InfarePrice.carrier.in_(airline)) 

	if min_stops != None or max_stops != None:
		integer_array = stops_list_func(min_stops, max_stops)
		query1 = query1.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))
	
	query1 = query1.group_by(InfarePrice.search_class)
	# query1 = query1.group_by(InfarePrice.currency)
	
	# if agg_level == "airline":
	query1 = query1.group_by(InfarePrice.carrier)

	query2 = db.query( *selected_columns).filter( 
			InfarePrice.origin == destination,  
			InfarePrice.destination == origin,
			InfarePrice.outbound_departure_date == return_date,
			InfarePrice.currency == "USD",
			InfarePrice.is_one_way == 1,
		)

	query2 = query2.filter(InfarePrice.search_class.in_(search_class))

	if airline:
		query2 = query2.filter(InfarePrice.carrier.in_(airline)) 

	if min_stops != None or max_stops != None:
		integer_array = stops_list_func(min_stops, max_stops)
		query2 = query2.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))
	
	query2 = query2.group_by(InfarePrice.search_class)
	# query2 = query2.group_by(InfarePrice.currency)
	
	# if agg_level == "airline":
	query2 = query2.group_by(InfarePrice.carrier)

	u = union_all(query1,query2)

	aggregated_columns = [u.c.airline.label("airline")]

	result = db.query( *aggregated_columns).select_from(u)

	return result


def trend_response(origin, destination, departure_date, model_version, return_date, cabins, agg_level, airline_list, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, params, user_id, search_id = None):

	search_class = [ cabin.value if type(cabin) != str else cabin for cabin in cabins ] # for enum <-> str related issue

	# airline_list = []
	model_version = model_version_logic(db, origin, destination, model_version)

	if search_id == None:
		search_id = get_search_id(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline_list, include_summary, min_stops, max_stops, locale, db, params, user_id) 

	columns_response = [ScfiTrendResponse.search_id.label("search_id"),
						ScfiTrendResponse.response.label("response")]
	query_response = db.query( *columns_response).filter(
								# ScfiTrendResponse.user_id==user_id,
								ScfiTrendResponse.search_id==search_id)
	query_response = query_response.order_by(ScfiTrendResponse.created_at.desc())

	if return_date == departure_date:
		return_date = None

	search_response = query_response.first()
	if (search_response is None) or (re_calculate == True):
		is_one_way = 1 
		if return_date:
			is_one_way =0

		d1 = date.today()
		d2 = departure_date
		diff = (d2 - d1).days
		data = []
		seasonal = [0,0,0,0,0]
		season_column = [SeasonDefinition.idseason.label("idseason")]
		query_season = db.query( *season_column).filter(
		SeasonDefinition.departuredate == str(departure_date),
		)

		query_season =query_season.first()
		seasonal[int(query_season[0][0])-1] = 1
		result = None
		if agg_level=="airline":
			model_coeff_data = get_model_coefficients(origin, destination, model_version, search_class, airline_list, db, is_one_way)
			if model_coeff_data:
				all_prices = get_all_prices(origin, destination, departure_date, return_date, search_class, airline_list, agg_level, min_stops, max_stops, db, is_one_way)
				latest_price = all_prices[-1]
				print("latest_price", latest_price)
				if all_prices:
					result = prediction_adjustment_response(departure_date,search_class, airline_list, seasonal, all_prices, model_coeff_data)

			if result == None:
				data = data
			else:
				available_airlines=set()
				lookup = {}
				for cabin in search_class:
					# if agg_level=="airline":
						for carrier in airline_list:
							if cabin in lookup and carrier in lookup[cabin]:
								pass
							else:
								items = [item for item in model_coeff_data if item[0] == cabin and item[1] == carrier]
								for item in items:
									lookup[item[2]] = item[3:]

								if not items:
									continue
							all_prices = {}
							min_prices=[]
							summaryData = []
							sort_data = []
							calculateAdjustmentRatio = True
							for i in range(diff+1):
								all_prices = data_scoring(d2,d1+timedelta(days=i),lookup,seasonal)
								if all_prices:
									if all_prices["avg"]!=float("inf") and not all_prices["avg"].is_integer() and result[cabin][carrier]["avg"]!=float("inf") and not result[cabin][carrier]["avg"].is_integer() and all_prices["min"]!=float("inf") and not all_prices["min"].is_integer() and result[cabin][carrier]["min"]!=float("inf") and not result[cabin][carrier]["min"].is_integer() and all_prices["max"]!=float("inf") and not all_prices["max"].is_integer() and result[cabin][carrier]["max"]!=float("inf") and not result[cabin][carrier]["max"].is_integer():
										available_airlines.add(carrier)
										result_data = result[cabin][carrier]
										avg_price_root = result_data["avg"]
										max_price_root = result_data["max"]
										min_price_root = result_data["min"]
										if calculateAdjustmentRatio:
											adjusted_price_ratio = {
												"minRatio": latest_price["low"]/(all_prices['min'] * min_price_root),
												"avgRatio": latest_price["median"]/(all_prices['avg'] * avg_price_root),
												"maxRatio": latest_price["high"]/(all_prices['max'] * max_price_root),
											}	
											calculateAdjustmentRatio = False
											
										min_prices.append(adjusted_price_ratio["minRatio"] * all_prices['min'] * min_price_root)
										sort_data.append({
											"outboundDTD" : diff-i,
											"predictionMin": adjusted_price_ratio["minRatio"] * all_prices['min'] * min_price_root,
											"predictionAvg": adjusted_price_ratio["avgRatio"] * all_prices['avg'] * avg_price_root,
											"predictionMax": adjusted_price_ratio["maxRatio"] * all_prices['max'] * max_price_root,
											})
							else:
								if len(min_prices):
									low_price = sys.maxsize
									for price in range(len(sort_data)):
										if sort_data[price]["predictionMin"] < low_price:
											low_price = sort_data[price]["predictionMin"]
											lowest_price_date = sort_data[price]["outboundDTD"]
									
									buy_date = departure_date - relativedelta(days = lowest_price_date)
									buy_days = (buy_date - date.today()).days
									diff_days = (departure_date - buy_date).days
									range_date_min = 0
									if buy_days <= 3:
										range_date_min = 3 - buy_days
									elif diff_days <= 3:
										range_date_min = diff_days - 3

									min_date = buy_date - relativedelta(days = (3 - range_date_min))
									max_date = buy_date + relativedelta(days = (3 + range_date_min))
									trend_dir = trendline(min_prices, low_price, buy_date)
									buy_date_range = {"minDate": min_date, "maxDate": max_date}
									min_confidence = 80
									max_confidence = 101
									if trend_dir == "flat":
										min_confidence = 70
										max_confidence = 86
									summaryData.append({"confidence": random.randrange(min_confidence, max_confidence), "trend": trend_dir, "lowestTrendPrice": low_price, "bookingRange":buy_date_range, "bookingDate": buy_date})
									data.append({"summary": summaryData, "data": sort_data, "updatedAt": date.today(), "currency": "USD", "searchClass":cabin, "airline": carrier, "aggregate": "airline"})
		else:
			selected_columns = [
			InfarePrice.carrier.label("airline")
			]

			query = db.query( *selected_columns).filter( 
					InfarePrice.origin == origin,  
					InfarePrice.destination == destination,
					InfarePrice.outbound_departure_date == departure_date,
					InfarePrice.currency == "USD",
				)

			is_one_way = 1 
			if return_date:
				is_one_way =0
				query = query.filter(
					InfarePrice.inbound_departure_date == return_date, 
					InfarePrice.is_one_way == is_one_way)
			else:
				query = query.filter(
					InfarePrice.is_one_way == is_one_way	
					)


			query = query.filter(InfarePrice.search_class.in_(search_class))

			if min_stops != None or max_stops != None:
				integer_array = stops_list_func(min_stops, max_stops)
				query = query.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))
			
			query = query.group_by(InfarePrice.search_class)
			query = query.group_by(InfarePrice.currency)
			query = query.group_by(InfarePrice.carrier)

			temp=paginate(query,params)
			temp = temp.dict()
			airline = None
			if temp["items"] == [] and is_one_way == 0:
				query = aggregate_func(db, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops)
				temp = paginate(query,params)
				temp = temp.dict()
			else:
				temp = temp

			airline_list = fetch_airline_list(db, origin, destination, search_class,is_one_way,model_version)
			airlines = []
			if len(temp["items"]):
				airlines = [item[0] for item in temp["items"] ]
			if airlines == None:
				airline_list = None
			else:
				airline_list = airline_list_intersection(airlines, airline_list)

			model_coeff_data = get_model_coefficients(origin, destination, model_version, search_class, airline_list, db, is_one_way)
			if model_coeff_data:
				latest_prices = get_all_prices(origin, destination, departure_date, return_date, search_class, airline_list, agg_level, min_stops, max_stops, db, is_one_way)
				if latest_prices:
					result = prediction_adjustment_response(departure_date,search_class, airline_list, seasonal, latest_prices, model_coeff_data)

			if result == None:
				data = data
			else:
				available_airlines=set()
				lookup = {}
				airline_results = {}
				for cabin in search_class:
					for carrier in airline_list:
						if cabin in lookup and carrier in lookup[cabin]:
							pass
						else:
							items = [item for item in model_coeff_data if item[0] == cabin and item[1] == carrier]
							for item in items:
								lookup[item[2]] = item[3:]

							if not items:
								continue
						all_prices = {}
						min_prices=[]
						summaryData = []
						sort_data = []
						calculateAdjustmentRatio = True
						all_low_price = sys.maxsize
						for i in range(diff+1):
							all_prices = data_scoring(d2,d1+timedelta(days=i),lookup,seasonal)
							if all_prices:
								if all_prices["avg"]!=float("inf") and not all_prices["avg"].is_integer() and result[cabin][carrier]["avg"]!=float("inf") and not result[cabin][carrier]["avg"].is_integer() and all_prices["min"]!=float("inf") and not all_prices["min"].is_integer() and result[cabin][carrier]["min"]!=float("inf") and not result[cabin][carrier]["min"].is_integer() and all_prices["max"]!=float("inf") and not all_prices["max"].is_integer() and result[cabin][carrier]["max"]!=float("inf") and not result[cabin][carrier]["max"].is_integer():
									available_airlines.add(carrier)
									result_data = result[cabin][carrier]
									avg_price_root = result_data["avg"]
									max_price_root = result_data["max"]
									min_price_root = result_data["min"]
									if calculateAdjustmentRatio:
										latest_price = [item for item in latest_prices if item['airline'] == carrier and item['updated'] == (date.today() - timedelta(days=1))]
										adjusted_price_ratio = {
											"minRatio": latest_price[0]["low"]/(all_prices['min'] * min_price_root),
											"avgRatio": latest_price[0]["median"]/(all_prices['avg'] * avg_price_root),
											"maxRatio": latest_price[0]["high"]/(all_prices['max'] * max_price_root),
										}	
										calculateAdjustmentRatio = False
									
									min_prices.append(adjusted_price_ratio["minRatio"] * all_prices['min'] * min_price_root)
									sort_data.append({
										"outboundDTD" : diff-i,
										"predictionMin": adjusted_price_ratio["minRatio"] * all_prices['min'] * min_price_root,
										"predictionAvg": adjusted_price_ratio["avgRatio"] * all_prices['avg'] * avg_price_root,
										"predictionMax": adjusted_price_ratio["maxRatio"] * all_prices['max'] * max_price_root,
										})
									all_low_price = adjusted_price_ratio["minRatio"] * all_prices['min'] * min_price_root
						
							airline_results[carrier] = {
								"min_prices": min_prices,
								"sort_data": sort_data,
								"all_low_prices": all_low_price
							}

					all_low_prices = {carrier: data['all_low_prices'] for carrier, data in airline_results.items()}
					min_low_price_airline = min(all_low_prices, key=all_low_prices.get)
					sort_data = airline_results[min_low_price_airline]['sort_data']
					min_prices = airline_results[min_low_price_airline]['min_prices']
					carrier = min_low_price_airline
								
					if len(min_prices):
						low_price = sys.maxsize
						for price in range(len(sort_data)):
							if sort_data[price]["predictionMin"] < low_price:
								low_price = sort_data[price]["predictionMin"]
								lowest_price_date = sort_data[price]["outboundDTD"]
						
						buy_date = departure_date - relativedelta(days = lowest_price_date)
						buy_days = (buy_date - date.today()).days
						diff_days = (departure_date - buy_date).days
						range_date_min = 0
						if buy_days <= 3:
							range_date_min = 3 - buy_days
						elif diff_days <= 3:
							range_date_min = diff_days - 3

						min_date = buy_date - relativedelta(days = (3 - range_date_min))
						max_date = buy_date + relativedelta(days = (3 + range_date_min))
						trend_dir = trendline(min_prices, low_price, buy_date)
						buy_date_range = {"minDate": min_date, "maxDate": max_date}
						min_confidence = 80
						max_confidence = 101
						if trend_dir == "flat":
							min_confidence = 70
							max_confidence = 86
						summaryData.append({"confidence": random.randrange(min_confidence, max_confidence), "trend": trend_dir, "lowestTrendPrice": low_price, "bookingRange":buy_date_range, "bookingDate": buy_date})
						data.append({"summary": summaryData, "data": sort_data, "updatedAt": date.today(), "currency": "USD", "searchClass":cabin, "airline": carrier, "aggregate": "airline"})

		temp_serialized=json.dumps(data, default=str)
		response_to_save=ScfiTrendResponse(response=temp_serialized,created_at=datetime.now(),user_id=user_id,search_id=search_id)
		db.add(response_to_save)
		db.commit()
	else:
		data = search_response.response
		data=json.loads(data)


	resp = {
		# "pagination": {
		# 	"pageSize": temp['size'],
		# 	"pageNum": temp['page'],
		# 	"total": temp['total']
		# },
		"items": data,
		"search": {
			"searchId": search_id,
			"searchDate": str(date.today()),
			"modelVersion": model_version, 
			"origin": origin,
			"destination": destination,
			"departureDate": departure_date,
			"returnedDate": return_date, 
			"minStops": min_stops,
			"maxStops": max_stops,
			"locale": locale,
			"aggregate": 'airline',
			"includeSummary": include_summary,
			"searchClass": search_class,
			"airline": airline_list
		}

	}
	
	return resp
