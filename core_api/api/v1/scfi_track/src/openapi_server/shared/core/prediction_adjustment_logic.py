from sqlalchemy import func, union_all
from sqlalchemy.orm import Session
from openapi_server.shared.models.model_files import ModelCoeff
from openapi_server.shared.models.infare_prices import InfarePrice
from datetime import date, timedelta
from openapi_server.shared.core.infare_model_scoring import data_scoring
from openapi_server.shared.core.price_logic import get_query,  one_way_adjustment_func
from collections import defaultdict

def adjusting_observation_dates(temp, end_date):
	data = sorted(temp, key=lambda x: x['updated'])
	airline_data = {}
	for entry in data:
		airline = entry['airline']
		if airline not in airline_data:
			airline_data[airline] = []
		airline_data[airline].append(entry)

	new_data = []
	for airline, entries in airline_data.items():
		previous_entry = None
		for entry in entries:
			new_data.append(entry.copy())
			if previous_entry is None:
				previous_entry = entry
				continue

			current_date = entry['updated']
			previous_date = previous_entry['updated']
			while previous_date + timedelta(days=1) < current_date:
				missing_date = previous_date + timedelta(days=1)
				missing_entry = previous_entry.copy()
				missing_entry['updated'] = missing_date
				new_data.append(missing_entry)
				previous_date = missing_date

			previous_entry = entry
		while previous_entry['updated'] < end_date:
			next_date = previous_entry['updated'] + timedelta(days=1)
			next_entry = previous_entry.copy()
			next_entry['updated'] = next_date
			new_data.append(next_entry)
			previous_entry = next_entry

	return new_data

def get_model_coefficients_default(origin, destination, model_version, search_class, airline_list, db, is_one_way):
	columns = [ModelCoeff.search_class.label("searchClass"), ModelCoeff.carrier.label("airline"), 
				ModelCoeff.currency.label("currency"), ModelCoeff.version.label("version"), 
				ModelCoeff.type.label("type"),ModelCoeff.Intercept.label("Intercept"),ModelCoeff.coefDate.label("coefDate"),ModelCoeff.coefDOW.label("coefDOW"),ModelCoeff.coefDTD.label("coefDTD"),ModelCoeff.v_season_1.label("v_season_1"),ModelCoeff.v_season_2.label("v_season_2"),
				ModelCoeff.v_season_3.label("v_season_3"),ModelCoeff.v_season_4.label("v_season_4"),ModelCoeff.v_season_5.label("v_season_5"),ModelCoeff.dep_sin_1.label("dep_sin_1"),ModelCoeff.dep_sin_2.label("dep_sin_2"),ModelCoeff.dep_sin_3.label("dep_sin_3"),
				ModelCoeff.dep_sin_4.label("dep_sin_4"),ModelCoeff.dep_sin_5.label("dep_sin_5"),ModelCoeff.dep_sin_6.label("dep_sin_6"),ModelCoeff.dep_sin_7.label("dep_sin_7"),ModelCoeff.dep_sin_8.label("dep_sin_8"),ModelCoeff.dep_sin_9.label("dep_sin_9"),
				ModelCoeff.dep_sin_10.label("dep_sin_10"),ModelCoeff.dep_sin_11.label("dep_sin_11"),ModelCoeff.dep_sin_12.label("dep_sin_12"),ModelCoeff.dep_sin_13.label("dep_sin_13"),ModelCoeff.dep_sin_14.label("dep_sin_14"),ModelCoeff.dep_sin_15.label("dep_sin_15"),
				ModelCoeff.dep_cos_1.label("dep_cos_1"),ModelCoeff.dep_cos_2.label("dep_cos_2"),ModelCoeff.dep_cos_3.label("dep_cos_3"),ModelCoeff.dep_cos_4.label("dep_cos_4"),ModelCoeff.dep_cos_5.label("dep_cos_5"),ModelCoeff.dep_cos_6.label("dep_cos_6"),
				ModelCoeff.dep_cos_7.label("dep_cos_7"),ModelCoeff.dep_cos_8.label("dep_cos_8"),ModelCoeff.dep_cos_9.label("dep_cos_9"),ModelCoeff.dep_cos_10.label("dep_cos_10"),ModelCoeff.dep_cos_11.label("dep_cos_11"),ModelCoeff.dep_cos_12.label("dep_cos_12"),
				ModelCoeff.dep_cos_13.label("dep_cos_13"),ModelCoeff.dep_cos_14.label("dep_cos_14"),ModelCoeff.dep_cos_15.label("dep_cos_15"),ModelCoeff.dtd_sin_1.label("dtd_sin_1"),ModelCoeff.dtd_sin_2.label("dtd_sin_2"),ModelCoeff.dtd_sin_3.label("dtd_sin_3"),
				ModelCoeff.dtd_sin_4.label("dtd_sin_4"),ModelCoeff.dtd_sin_5.label("dtd_sin_5"),ModelCoeff.dtd_sin_6.label("dtd_sin_6"),ModelCoeff.dtd_sin_7.label("dtd_sin_7"),ModelCoeff.dtd_sin_8.label("dtd_sin_8"),ModelCoeff.dtd_sin_9.label("dtd_sin_9"),
				ModelCoeff.dtd_sin_10.label("dtd_sin_10"),ModelCoeff.dtd_sin_11.label("dtd_sin_11"),ModelCoeff.dtd_sin_12.label("dtd_sin_12"),ModelCoeff.dtd_sin_13.label("dtd_sin_13"),ModelCoeff.dtd_sin_14.label("dtd_sin_14"),ModelCoeff.dtd_sin_15.label("dtd_sin_15"),
				ModelCoeff.dtd_cos_1.label("dtd_cos_1"),ModelCoeff.dtd_cos_2.label("dtd_cos_2"),ModelCoeff.dtd_cos_3.label("dtd_cos_3"),ModelCoeff.dtd_cos_4.label("dtd_cos_4"),ModelCoeff.dtd_cos_5.label("dtd_cos_5"),ModelCoeff.dtd_cos_6.label("dtd_cos_6"),ModelCoeff.dtd_cos_7.label("dtd_cos_7"),
				ModelCoeff.dtd_cos_8.label("dtd_cos_8"),ModelCoeff.dtd_cos_9.label("dtd_cos_9"),ModelCoeff.dtd_cos_10.label("dtd_cos_10"),ModelCoeff.dtd_cos_11.label("dtd_cos_11"),ModelCoeff.dtd_cos_12.label("dtd_cos_12"),ModelCoeff.dtd_cos_13.label("dtd_cos_13"),ModelCoeff.dtd_cos_14.label("dtd_cos_14"),ModelCoeff.dtd_cos_15.label("dtd_cos_15")
				]
	
	query_model = db.query(*columns).filter(
		ModelCoeff.carrier.in_(airline_list),
		ModelCoeff.origin==origin,
		ModelCoeff.destination==destination,
		ModelCoeff.search_class.in_(search_class),
		ModelCoeff.is_one_way==is_one_way,
		# ModelCoeff.currency == 'USD',
		ModelCoeff.version == model_version,
		ModelCoeff.is_deleted == False)
	query_model=query_model.group_by(ModelCoeff.search_class)
	query_model=query_model.group_by(ModelCoeff.carrier)
	query_model = query_model.group_by(ModelCoeff.id)
	items_list=query_model.all()
	return items_list

def get_model_coefficients(
	origin,
	destination,
	model_version,
	search_class,
	airline_list,
	db,
	is_one_way
):
	if isinstance(model_version, dict):
		# Handle case where model_version is a dictionary
		columns = [ModelCoeff.search_class.label("searchClass"), ModelCoeff.carrier.label("airline"),
				   ModelCoeff.currency.label("currency"), ModelCoeff.version.label("version"), 
				   ModelCoeff.type.label("type"), ModelCoeff.Intercept.label("Intercept"),
				   ModelCoeff.coefDate.label("coefDate"), ModelCoeff.coefDOW.label("coefDOW"),
				   ModelCoeff.coefDTD.label("coefDTD"), ModelCoeff.v_season_1.label("v_season_1"),
				   ModelCoeff.v_season_2.label("v_season_2"), ModelCoeff.v_season_3.label("v_season_3"),
				   ModelCoeff.v_season_4.label("v_season_4"), ModelCoeff.v_season_5.label("v_season_5"),
				   ModelCoeff.dep_sin_1.label("dep_sin_1"), ModelCoeff.dep_sin_2.label("dep_sin_2"),
				   ModelCoeff.dep_sin_3.label("dep_sin_3"), ModelCoeff.dep_sin_4.label("dep_sin_4"),
				   ModelCoeff.dep_sin_5.label("dep_sin_5"), ModelCoeff.dep_sin_6.label("dep_sin_6"),
				   ModelCoeff.dep_sin_7.label("dep_sin_7"), ModelCoeff.dep_sin_8.label("dep_sin_8"),
				   ModelCoeff.dep_sin_9.label("dep_sin_9"), ModelCoeff.dep_sin_10.label("dep_sin_10"),
				   ModelCoeff.dep_sin_11.label("dep_sin_11"), ModelCoeff.dep_sin_12.label("dep_sin_12"),
				   ModelCoeff.dep_sin_13.label("dep_sin_13"), ModelCoeff.dep_sin_14.label("dep_sin_14"),
				   ModelCoeff.dep_sin_15.label("dep_sin_15"), ModelCoeff.dep_cos_1.label("dep_cos_1"),
				   ModelCoeff.dep_cos_2.label("dep_cos_2"), ModelCoeff.dep_cos_3.label("dep_cos_3"),
				   ModelCoeff.dep_cos_4.label("dep_cos_4"), ModelCoeff.dep_cos_5.label("dep_cos_5"),
				   ModelCoeff.dep_cos_6.label("dep_cos_6"), ModelCoeff.dep_cos_7.label("dep_cos_7"),
				   ModelCoeff.dep_cos_8.label("dep_cos_8"), ModelCoeff.dep_cos_9.label("dep_cos_9"),
				   ModelCoeff.dep_cos_10.label("dep_cos_10"), ModelCoeff.dep_cos_11.label("dep_cos_11"),
				   ModelCoeff.dep_cos_12.label("dep_cos_12"), ModelCoeff.dep_cos_13.label("dep_cos_13"),
				   ModelCoeff.dep_cos_14.label("dep_cos_14"), ModelCoeff.dep_cos_15.label("dep_cos_15"),
				   ModelCoeff.dtd_sin_1.label("dtd_sin_1"), ModelCoeff.dtd_sin_2.label("dtd_sin_2"),
				   ModelCoeff.dtd_sin_3.label("dtd_sin_3"), ModelCoeff.dtd_sin_4.label("dtd_sin_4"),
				   ModelCoeff.dtd_sin_5.label("dtd_sin_5"), ModelCoeff.dtd_sin_6.label("dtd_sin_6"),
				   ModelCoeff.dtd_sin_7.label("dtd_sin_7"), ModelCoeff.dtd_sin_8.label("dtd_sin_8"),
				   ModelCoeff.dtd_sin_9.label("dtd_sin_9"), ModelCoeff.dtd_sin_10.label("dtd_sin_10"),
				   ModelCoeff.dtd_sin_11.label("dtd_sin_11"), ModelCoeff.dtd_sin_12.label("dtd_sin_12"),
				   ModelCoeff.dtd_sin_13.label("dtd_sin_13"), ModelCoeff.dtd_sin_14.label("dtd_sin_14"),
				   ModelCoeff.dtd_sin_15.label("dtd_sin_15"), ModelCoeff.dtd_cos_1.label("dtd_cos_1"),
				   ModelCoeff.dtd_cos_2.label("dtd_cos_2"), ModelCoeff.dtd_cos_3.label("dtd_cos_3"),
				   ModelCoeff.dtd_cos_4.label("dtd_cos_4"), ModelCoeff.dtd_cos_5.label("dtd_cos_5"),
				   ModelCoeff.dtd_cos_6.label("dtd_cos_6"), ModelCoeff.dtd_cos_7.label("dtd_cos_7"),
				   ModelCoeff.dtd_cos_8.label("dtd_cos_8"), ModelCoeff.dtd_cos_9.label("dtd_cos_9"),
				   ModelCoeff.dtd_cos_10.label("dtd_cos_10"), ModelCoeff.dtd_cos_11.label("dtd_cos_11"),
				   ModelCoeff.dtd_cos_12.label("dtd_cos_12"), ModelCoeff.dtd_cos_13.label("dtd_cos_13"),
				   ModelCoeff.dtd_cos_14.label("dtd_cos_14"), ModelCoeff.dtd_cos_15.label("dtd_cos_15")]

		query_model = db.query(*columns).filter(
			ModelCoeff.carrier.in_(airline_list),
			ModelCoeff.origin == origin,
			ModelCoeff.destination == destination,
			ModelCoeff.search_class.in_(search_class),
			ModelCoeff.is_one_way == is_one_way,
			# ModelCoeff.currency == 'USD',
			ModelCoeff.is_deleted == False,
		)

		# Filter by model_version per airline
		query_model = query_model.filter(ModelCoeff.version.in_(list(model_version.values())))

		query_model = query_model.group_by(ModelCoeff.search_class)
		query_model = query_model.group_by(ModelCoeff.carrier)
		query_model = query_model.group_by(ModelCoeff.id)
		items_list = query_model.all()
		return items_list
	else:
		# Default behavior when model_version is a single value
		return get_model_coefficients_default(origin, destination, model_version, search_class, airline_list, db, is_one_way)
		
def get_all_prices_round_trip_spl(origin, destination, departure_date, return_date, search_class, airline_list, agg_level, min_stops, max_stops, db):
	end_date = date.today() - timedelta(days=1)
	observation_days = 15
	agg_level = "airline"
	query1 = get_query(db, agg_level, origin, destination, departure_date, departure_date + timedelta(days=7), search_class, airline_list, min_stops, max_stops, observation_days)
	query2 = get_query(db, agg_level, destination, origin,  return_date, return_date + timedelta(days=7), search_class, airline_list, min_stops, max_stops, observation_days)
	if len(query1.all()) == 0 or len(query2.all()) == 0:
		return []

	
	temp1 = query1.all()
	temp2 = query2.all()
	for idx in range(len(temp1)):
		temp1[idx]=dict(temp1[idx])
	for idx in range(len(temp2)):
		temp2[idx]=dict(temp2[idx])
	query1_result = adjusting_observation_dates(temp1, end_date)
	query2_result = adjusting_observation_dates(temp2, end_date)

	observation_date_list = [(date.today() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(observation_days, 0, -1)]
	common_airlines = list(set(item['airline'] for item in query1_result) & set(item['airline'] for item in query2_result))

	# Filter the results to include only the common airlines
	filtered_query1_result = [item for item in query1_result if item['airline'] in common_airlines]
	filtered_query2_result = [item for item in query2_result if item['airline'] in common_airlines]


	data_dict = {}
	for cabin in search_class:
		data_dict[cabin] = {}
		for carrier in common_airlines:
			data_dict[cabin][carrier] = {}
			for item in filtered_query1_result:
				if item['updated'].strftime('%Y-%m-%d') in observation_date_list and item['airline'] == carrier and item['searchClass'] == cabin:
					data_dict[cabin][carrier][item['updated']] = item

			for item in filtered_query2_result:
				if item['updated'] in data_dict[cabin][carrier] and item['updated'].strftime('%Y-%m-%d') in observation_date_list and item['airline'] == carrier and item['searchClass'] == cabin:
					existing_item = data_dict[cabin][carrier][item['updated']]
					existing_item['high'] = ((existing_item['high'] + item['high']) / 2)
					existing_item['low'] = ((existing_item['low'] + item['low']) / 2)
					existing_item['median'] = ((existing_item['median'] + item['median']) / 2)
	modified_data = []
	for search_class, carriers in data_dict.items():
		for carrier, items in carriers.items():
			for cred, details in items.items():
				modified_data.append(details)

	temp = modified_data

	for idx in range(len(temp)):
		temp[idx]=dict(temp[idx])
	
	return adjusting_observation_dates(temp, end_date)


def get_all_prices(origin, destination, departure_date, return_date, search_class, airline_list, agg_level, min_stops, max_stops, db, is_one_way):
	observation_days = 15
	agg_level = "airline"
	end_date = date.today() - timedelta(days=1)
	query = get_query(db, agg_level, origin, destination, departure_date, return_date, search_class, airline_list, min_stops, max_stops, observation_days)
	temp = query.all()
	
	if temp == [] and is_one_way == 1:
		query = one_way_adjustment_func(db, agg_level, origin, destination, departure_date, departure_date + timedelta(days=7), search_class, airline_list, min_stops, max_stops, observation_days)
		temp1 = query.all()
		for idx in range(len(temp1)):
			temp1[idx]=dict(temp1[idx])
		
		temp = temp1

	if temp == [] and is_one_way == 0:
		# temp = aggregate_func(db, agg_level, origin, destination, departure_date, return_date, search_class, airline_list, min_stops, max_stops, observation_days)
		query1 = get_query(db, agg_level, origin, destination, departure_date, None, search_class, airline_list, min_stops, max_stops, observation_days)
		query2 = get_query(db, agg_level, destination, origin,  return_date, None, search_class, airline_list, min_stops, max_stops, observation_days)
		if len(query1.all()) == 0 or len(query2.all()) == 0:
			return []

		temp1 = query1.all()
		temp2 = query2.all()
		for idx in range(len(temp1)):
			temp1[idx] = dict(temp1[idx])
		for idx in range(len(temp2)):
			temp2[idx] = dict(temp2[idx])
		query1_result = adjusting_observation_dates(temp1, end_date)
		query2_result = adjusting_observation_dates(temp2, end_date)

		observation_date_list = [(date.today() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(observation_days, 0, -1)]

		# Find common airlines between the two query results
		common_airlines = list(set(item['airline'] for item in query1_result) & set(item['airline'] for item in query2_result))

		# Filter the results to include only the common airlines
		filtered_query1_result = [item for item in query1_result if item['airline'] in common_airlines]
		filtered_query2_result = [item for item in query2_result if item['airline'] in common_airlines]

		data_dict = {}
		for cabin in search_class:
			data_dict[cabin] = {}
			for carrier in common_airlines:
				data_dict[cabin][carrier] = {}
				for item in filtered_query1_result:
					if item['updated'].strftime('%Y-%m-%d') in observation_date_list and item['airline'] == carrier and item['searchClass'] == cabin:
						data_dict[cabin][carrier][item['updated']] = item

				for item in filtered_query2_result:
					if item['updated'] in data_dict[cabin][carrier] and item['updated'].strftime('%Y-%m-%d') in observation_date_list and item['airline'] == carrier and item['searchClass'] == cabin:
						existing_item = data_dict[cabin][carrier][item['updated']]
						existing_item['high'] += item['high']
						existing_item['low'] += item['low']
						existing_item['median'] += item['median']
		modified_data = []
		for search_class, carriers in data_dict.items():
			for carrier, items in carriers.items():
				for cred, details in items.items():
					modified_data.append(details)

		temp = modified_data

	else:
		temp = temp

	for idx in range(len(temp)):
		temp[idx]=dict(temp[idx])
	
	return adjusting_observation_dates(temp, end_date)

def prediction_adjustment_response(departure_date,search_class, airline_list, seasonal, data, model_coeff_data):
	lookup = {}
	pre_prices = {}

	observation_date_list = []
	for i in range(14,0,-1):
		day = (date.today() - timedelta(days=i)).strftime("%Y-%m-%d")
		observation_date_list.append(day)


	for cabin in search_class:
		for carrier in airline_list:
			items = [item for item in model_coeff_data if item[0] == cabin and item[1]  == carrier]
			for item in items:
				lookup[item[2]] = item[3:]

			all_prices = {}
			temp1 = lookup
			min_price = 1
			max_price = 1
			avg_price = 1
			for observation_date in observation_date_list:
				d1 = observation_date
				d2 = departure_date
				all_prices = data_scoring(d2,d1,temp1,seasonal)
				filtered_data = [item for item in data if item['airline'] == carrier and item['updated'].strftime('%Y-%m-%d') == observation_date]
				if all_prices and filtered_data:
					if all_prices["avg"]!=float("inf") and not all_prices["avg"].is_integer() and all_prices["min"]!=float("inf") and not all_prices["min"].is_integer() and all_prices["max"]!=float("inf") and not all_prices["max"].is_integer():		
						min_price *= (filtered_data[0]["low"] / all_prices["min"])
						max_price *= (filtered_data[0]["high"] / all_prices["max"])
						avg_price *= (filtered_data[0]["median"] / all_prices["avg"])
			
			if cabin in pre_prices and carrier in pre_prices[cabin]:
				pass
			else:
				if cabin not in pre_prices:
					pre_prices[cabin] = {}
				if carrier not in pre_prices[cabin]:
					pre_prices[cabin][carrier] = {}
				min_price_root = min_price ** (1/14)
				max_price_root = max_price ** (1/14)
				avg_price_root = avg_price ** (1/14)
				pre_prices[cabin][carrier]["min"] = min_price_root
				pre_prices[cabin][carrier]["max"] = max_price_root
				pre_prices[cabin][carrier]["avg"] = avg_price_root

	return pre_prices

def get_unique_model_coeff_data(model_coeff_data):
    # Step 1: Group data by airline and currency
    grouped = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for row in model_coeff_data:
        _, airline, currency, version, stat = row[:5]
        grouped[airline][currency][version].append(row)

    # Step 2: For each airline, determine preferred currency using the corrected logic
    filtered_result = []
    for airline, currencies in grouped.items():
        preferred_currency = None

        if 'USD' in currencies:
            # Step 2a: If USD exists, pick highest version of USD
            max_usd_version = max(currencies['USD'].keys())
            preferred_currency = 'USD'
            filtered_result.extend(currencies['USD'][max_usd_version])
        else:
            # Step 2b: No USD, find currency/currencies with highest version
            currency_versions = {currency: max(versions.keys()) for currency, versions in currencies.items()}
            max_version = max(currency_versions.values())
            # Get all currencies with that max version
            top_currencies = [c for c, v in currency_versions.items() if v == max_version]
            # Pick the alphabetically first among them
            preferred_currency = sorted(top_currencies)[0]
            filtered_result.extend(currencies[preferred_currency][max_version])
    
    return filtered_result