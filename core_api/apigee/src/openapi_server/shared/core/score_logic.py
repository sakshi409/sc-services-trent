from fastapi_pagination.ext.sqlalchemy import paginate
from .search_id import get_search_id

import sqlalchemy
from sqlalchemy import func, union_all
from sqlalchemy.orm import Session
import json
import enum
from datetime import date, datetime, timedelta
import pandas as pd
import numpy as np
from openapi_server.shared.models.model_files import ModelCoeff, SeasonDefinition
from openapi_server.shared.models.infare_prices import InfarePrice
from openapi_server.shared.models.infare_request import SearchRequest,ScfiScoreResponse
from openapi_server.shared.core.infare_model_scoring import data_scoring, model_version_logic, stops_list_func
from openapi_server.shared.core.prediction_adjustment_logic import prediction_adjustment_response
from openapi_server.shared.core.airline_list_function import fetch_airline_list, airline_list_intersection
from openapi_server.models.search_class_enum import SearchClassEnum 
from openapi_server.models.aggregate_level_enum import AggregateLevelEnum 

def get_query(db: Session, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops):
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
	if airline:
		query = query.filter(InfarePrice.carrier.in_(airline)) 

	if min_stops != None or max_stops != None:
		integer_array = stops_list_func(min_stops, max_stops)
		query = query.filter(InfarePrice.outbound_stop_over_count_list.overlap(integer_array))

	query = query.group_by(InfarePrice.search_class)
	# query = query.group_by(InfarePrice.currency)
	query = query.group_by(InfarePrice.carrier)
	
	return query



def aggregate_func(db: Session, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops):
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
	query2 = query2.group_by(InfarePrice.carrier)
	
	u = union_all(query1, query2)
	aggregated_columns = [
		u.c.airline.label("airline")]

	result = db.query(*aggregated_columns).select_from(u)

	return result

def trendline(data, order=1):
	index = [ i for i in range(len(data))]
	trend_dir='same'
	if len(index) == 1:
		return trend_dir
	coeffs = np.polyfit(index,data, order)
	slope = coeffs[-2]
	trend_indication = float(slope)
	
	if trend_indication>0:
		trend_dir='inc'
	elif trend_indication<0:
		trend_dir='dec'
	return trend_dir

def calc_score(prices, trend_dir):
	# print(prices, trend_dir)	
	threshold_pct = 1
	volatile_threshold_pct = 5
	score = "risky" 
	# print(avg_prices)

	# volatility calc
	df = pd.DataFrame({'avg_prices': prices["avg"]})
	df['daily_returns']=(df['avg_prices'].pct_change())*100
	daily_volatility = df["daily_returns"].std()
	# print(daily_volatility)
	if daily_volatility > volatile_threshold_pct:
		return score

	if trend_dir == "dec":
		min_value = min(prices["min"])
		min_threshold = prices["min"][0] - threshold_pct/100 * prices["min"][0]
		# print(trend_dir, min_value, prices["min"][0], min_threshold)
		if min_value <= min_threshold:
			score = "high"
		else:
			score = "low"
	else:
		max_value = max(prices["max"])
		max_threshold = prices["max"][0] + threshold_pct/100 * prices["max"][0]
		# print(trend_dir, max_value,  prices["max"][0], max_threshold)
		if max_value >= max_threshold:
			score = "low"
		else:
			score = "high"

	return score


def score_response(origin, destination, departure_date, model_version, return_date, cabins, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db: Session, params, user_id, search_id = None):

	search_class = [ cabin.value if type(cabin) != str else cabin for cabin in cabins ] # for enum <-> str related issue
	
	model_version = model_version_logic(db, origin, destination, model_version)

	is_one_way=0
	if return_date == None:
		# return_date = departure_date
		is_one_way = 1


	if search_id == None:
		search_id = get_search_id(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, locale, db, params, user_id)

	columns_response = [ScfiScoreResponse.search_id.label("search_id"),
						ScfiScoreResponse.response.label("response")]
	query_response = db.query( *columns_response).filter(
								# ScfiScoreResponse.user_id==user_id,
								ScfiScoreResponse.search_id==search_id)

	query_response = query_response.order_by(ScfiScoreResponse.created_at.desc())

	if return_date == departure_date:
		return_date = None
	
	search_response = query_response.first()
	if (search_response == None) or (re_calculate == True):
		query = get_query(db, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops)
		temp=paginate(query,params)
		temp = temp.dict()
		if temp["items"] == [] and is_one_way == 0:
			query = aggregate_func(db, agg_level, origin, destination, departure_date, return_date, search_class, airline, min_stops, max_stops)
			temp = paginate(query,params)
			temp = temp.dict()
		else:
			temp = temp

		# = "model_files/" 
		#model_coeff = pd.read_csv(file_directory + "Model_coefficients_carrier.csv")
		#season_def = pd.read_csv(file_directory + "Season_Definition.csv")

		
		# airline_list = fetch_airline_list(model_coeff, origin, destination, search_class)
		airline_list = fetch_airline_list(db, origin, destination, search_class,is_one_way,model_version)
		airlines = []
		if len(temp["items"]):
			airlines = [item[0] for item in temp["items"] ]
		if airlines == None:
			airline_list = None
		else:
			airline_list = airline_list_intersection(airlines, airline_list)


		seasonal = [0,0,0,0,0]
		#temp_season = season_def[ season_def["DepartureDate"]== str(departure_date.date()) ]['IDSeason'].values
		season_column = [SeasonDefinition.idseason.label("idseason")]
		query_season = db.query( *season_column).filter(
		SeasonDefinition.departuredate == str(departure_date),
		)
		query_season =query_season.first()
		seasonal[int(query_season[0][0])-1] = 1
		
		updated_data = []
		if airline_list == None:
			updated_data = updated_data
		else:
			d1 = date.today()
			d2 = departure_date
			days_to_departure=(d2-d1).days
			
			passing_columns = [ModelCoeff.type.label("type"),ModelCoeff.Intercept.label("Intercept"),ModelCoeff.coefDate.label("coefDate"),ModelCoeff.coefDOW.label("coefDOW"),ModelCoeff.coefDTD.label("coefDTD"),ModelCoeff.v_season_1.label("v_season_1"),ModelCoeff.v_season_2.label("v_season_2"),
				ModelCoeff.v_season_3.label("v_season_3"),ModelCoeff.v_season_4.label("v_season_4"),ModelCoeff.v_season_5.label("v_season_5"),ModelCoeff.dep_sin_1.label("dep_sin_1"),ModelCoeff.dep_sin_2.label("dep_sin_2"),ModelCoeff.dep_sin_3.label("dep_sin_3"),
				ModelCoeff.dep_sin_4.label("dep_sin_4"),ModelCoeff.dep_sin_5.label("dep_sin_5"),ModelCoeff.dep_sin_6.label("dep_sin_6"),ModelCoeff.dep_sin_7.label("dep_sin_7"),ModelCoeff.dep_sin_8.label("dep_sin_8"),ModelCoeff.dep_sin_9.label("dep_sin_9"),
				ModelCoeff.dep_sin_10.label("dep_sin_10"),ModelCoeff.dep_sin_11.label("dep_sin_11"),ModelCoeff.dep_sin_12.label("dep_sin_12"),ModelCoeff.dep_sin_13.label("dep_sin_13"),ModelCoeff.dep_sin_14.label("dep_sin_14"),ModelCoeff.dep_sin_15.label("dep_sin_15"),
				ModelCoeff.dep_cos_1.label("dep_cos_1"),ModelCoeff.dep_cos_2.label("dep_cos_2"),ModelCoeff.dep_cos_3.label("dep_cos_3"),ModelCoeff.dep_cos_4.label("dep_cos_4"),ModelCoeff.dep_cos_5.label("dep_cos_5"),ModelCoeff.dep_cos_6.label("dep_cos_6"),
				ModelCoeff.dep_cos_7.label("dep_cos_7"),ModelCoeff.dep_cos_8.label("dep_cos_8"),ModelCoeff.dep_cos_9.label("dep_cos_9"),ModelCoeff.dep_cos_10.label("dep_cos_10"),ModelCoeff.dep_cos_11.label("dep_cos_11"),ModelCoeff.dep_cos_12.label("dep_cos_12"),
				ModelCoeff.dep_cos_13.label("dep_cos_13"),ModelCoeff.dep_cos_14.label("dep_cos_14"),ModelCoeff.dep_cos_15.label("dep_cos_15"),ModelCoeff.dtd_sin_1.label("dtd_sin_1"),ModelCoeff.dtd_sin_2.label("dtd_sin_2"),ModelCoeff.dtd_sin_3.label("dtd_sin_3"),
				ModelCoeff.dtd_sin_4.label("dtd_sin_4"),ModelCoeff.dtd_sin_5.label("dtd_sin_5"),ModelCoeff.dtd_sin_6.label("dtd_sin_6"),ModelCoeff.dtd_sin_7.label("dtd_sin_7"),ModelCoeff.dtd_sin_8.label("dtd_sin_8"),ModelCoeff.dtd_sin_9.label("dtd_sin_9"),
				ModelCoeff.dtd_sin_10.label("dtd_sin_10"),ModelCoeff.dtd_sin_11.label("dtd_sin_11"),ModelCoeff.dtd_sin_12.label("dtd_sin_12"),ModelCoeff.dtd_sin_13.label("dtd_sin_13"),ModelCoeff.dtd_sin_14.label("dtd_sin_14"),ModelCoeff.dtd_sin_15.label("dtd_sin_15"),
				ModelCoeff.dtd_cos_1.label("dtd_cos_1"),ModelCoeff.dtd_cos_2.label("dtd_cos_2"),ModelCoeff.dtd_cos_3.label("dtd_cos_3"),ModelCoeff.dtd_cos_4.label("dtd_cos_4"),ModelCoeff.dtd_cos_5.label("dtd_cos_5"),ModelCoeff.dtd_cos_6.label("dtd_cos_6"),ModelCoeff.dtd_cos_7.label("dtd_cos_7"),
				ModelCoeff.dtd_cos_8.label("dtd_cos_8"),ModelCoeff.dtd_cos_9.label("dtd_cos_9"),ModelCoeff.dtd_cos_10.label("dtd_cos_10"),ModelCoeff.dtd_cos_11.label("dtd_cos_11"),ModelCoeff.dtd_cos_12.label("dtd_cos_12"),ModelCoeff.dtd_cos_13.label("dtd_cos_13"),ModelCoeff.dtd_cos_14.label("dtd_cos_14"),ModelCoeff.dtd_cos_15.label("dtd_cos_15")]
			
			result = prediction_adjustment_response(origin, destination, departure_date, model_version, return_date, search_class, airline_list, agg_level, min_stops, max_stops, db, seasonal, passing_columns)
			lookup = {}
			available_airlines=set()
			for cabin in search_class:
				if agg_level=="airline":
					for carrier in airline_list:
						if cabin in lookup and carrier in lookup[cabin]:
							pass
						else:
							query_model = db.query(*passing_columns).filter(
								ModelCoeff.carrier==carrier,
								ModelCoeff.origin==origin,
								ModelCoeff.destination==destination,
								ModelCoeff.search_class==cabin,
								ModelCoeff.is_one_way==is_one_way,
								ModelCoeff.version == model_version,
								ModelCoeff.is_deleted == False)
							query_model=query_model.group_by(ModelCoeff.search_class)
							query_model=query_model.group_by(ModelCoeff.carrier)
							query_model = query_model.group_by(ModelCoeff.id)
							items=query_model.all()

							if not items:
								continue

							if cabin not in lookup:
								lookup[cabin] = {}
							if carrier not in lookup[cabin]:
								lookup[cabin][carrier] = {}
							for item in items:
								lookup[cabin][carrier][item[0]] = item[1:]
						all_prices = {}
						max_prices=[]
						avg_prices=[]
						min_prices=[]
						for i in range(days_to_departure+1):
							# for price_type in price_list:
							# 	temp1 = lookup[cabin][carrier][price_type]
							temp1 = lookup[cabin][carrier]
							all_prices = data_scoring(d2,d1+timedelta(days=i),temp1,seasonal)

							if all_prices:
								if all_prices["min"]!=float("inf") and not all_prices["min"].is_integer():
									available_airlines.add(carrier)
									result_data = result[cabin][carrier]
									avg_price_root = result_data["avg"]
									max_price_root = result_data["max"]
									min_price_root = result_data["min"]
									avg_prices.append(all_prices["avg"] * avg_price_root)
									max_prices.append(all_prices["max"] * max_price_root)
									min_prices.append(all_prices["min"] * min_price_root)

						else:
							if not avg_prices:
								continue
							trend_dir = trendline(avg_prices)
							prices = {"avg": avg_prices, "max": max_prices, "min": min_prices}
							score = calc_score(prices, trend_dir )
							updated_data.append({
									"score": score,
									"updated": date.today(),
									"searchClass":cabin,
									"airline": carrier,
									"aggregate": "airline",
									"currency": "USD"
									})
				else:
					avg_prices_market=[]
					max_prices_market= []
					min_prices_market=[]
					for i in range(days_to_departure+1):
						avg_avg=0
						avg_min=0
						avg_max=0
						for carrier in airline_list:
							if cabin in lookup and carrier in lookup[cabin]:
								pass
							else:
								query_model = db.query(*passing_columns).filter(
									ModelCoeff.carrier==carrier,
									ModelCoeff.origin==origin,
									ModelCoeff.destination==destination,
									ModelCoeff.search_class==cabin,
									ModelCoeff.is_one_way==is_one_way,
									ModelCoeff.version == model_version,
									ModelCoeff.is_deleted == False)  
								query_model=query_model.group_by(ModelCoeff.search_class)
								query_model=query_model.group_by(ModelCoeff.carrier)
								query_model = query_model.group_by(ModelCoeff.id)
								items=query_model.all()

								if not items:
									continue

								if cabin not in lookup:
									lookup[cabin] = {}
								if carrier not in lookup[cabin]:
									lookup[cabin][carrier] = {}
								for item in items:
									lookup[cabin][carrier][item[0]] = item[1:]
							all_prices = {}
							# for price_type in price_list:
							temp1 = lookup[cabin][carrier]
							all_prices = data_scoring(d2,d1+timedelta(days=i),temp1,seasonal)
							if all_prices:
								if all_prices["min"]!=float("inf") and not all_prices["min"].is_integer():
									available_airlines.add(carrier)
									result_data = result[cabin][carrier]
									avg_price_root = result_data["avg"]
									max_price_root = result_data["max"]
									min_price_root = result_data["min"]
									avg_min=avg_min+(float(all_prices['min']) * min_price_root)
									avg_avg=avg_avg+(float(all_prices['avg']) * avg_price_root)
									avg_max=avg_max+(float(all_prices['max']) * max_price_root)
						else:
							if agg_level=='market' and len(available_airlines):
								avg_min=avg_min/len(available_airlines)
								avg_avg=avg_avg/len(available_airlines)
								avg_max=avg_max/len(available_airlines)
								avg_prices_market.append(avg_avg)
								min_prices_market.append(avg_min)
								max_prices_market.append(avg_max)

					if avg_prices_market:
						trend_dir=trendline(avg_prices_market)
						price= {"min": min_prices_market, "avg": avg_prices_market, "max": max_prices_market}
						score = calc_score(price, trend_dir )

						updated_data.append({
								"score": score,
								"updated": date.today(),
								"searchClass":cabin,
								"aggregate": "market",
								"currency": "USD",
								"airline": None
								})		
			
			temp['items']=updated_data
			temp_serialized=json.dumps(temp, default=str)
			response_to_save=ScfiScoreResponse(response=temp_serialized,created_at=datetime.now(),user_id=user_id,search_id=search_id)
			db.add(response_to_save)
			db.commit()
	else:
		temp = search_response.response
		temp=json.loads(temp)
		updated_data=temp['items']

	# airline_list = []
	
	# if airline:
	# 	airline_list = airline

	# else:	
	# departure query
	# query = get_query(db, agg_level, origin, destination, departure_date, search_class, airline, min_stops, max_stops)

	resp = {
		"pagination": {
			"pageSize": temp['size'],
			"pageNum": temp['page'],
			"total": temp['total']
		},
		"items": updated_data,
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
			"aggregate": agg_level,
			"includeSummary": include_summary,
			"searchClass": search_class,
			"airline": airline
		}

	}
	return resp
