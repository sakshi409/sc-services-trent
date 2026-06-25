import requests

import csv
from datetime import date
import json
import pandas as pd
import time

def check_resp():
	data = []
	my_dict = {}
	with open('final_model_coefficients.csv','r') as csv_file:
		csv_Dict_reader=csv.DictReader(csv_file)
		for idx, line in enumerate(csv_Dict_reader):
			if line["type"] != "min":
				continue
			origin = line["origin"]
			carrier = line["carrier"]
			destination = line["destination"]
			search_class = line["search_class"]
			currency = line["currency"]
			departure_date = date.today()
			agg_level = "market"
			params = {
				"origin": origin,
				"destination": destination,
				"departureDate": departure_date,
				"carrier": None,
				"searchClass": search_class,
				"aggregate": agg_level,
				"version": 3.0,
				"reCalculate": True
				}
			price_url = f"https://34.117.235.186.nip.io/api/v1/scfi/price/"
			trend_url = f"https://34.117.235.186.nip.io/api/v1/scfi/trend/"

			my_dict = {
				"origin": origin,
				"destination": destination,
				"carrier": carrier,
				"search_class": search_class,	
				"currency": currency, 
				"price_error": "",
				"price_min": "",
				"price_max": "",
				"price_avg": "",
				"price_status": "success",
				"trend_status": "success",
				"trend_error": "",	
				"prediction_max": "",
				"predicted_avg": "",	
				"prediction_min": "",
				"is_model_available": None
			}
			headers = {"x-apikey": "7afkYcDjGB6HIEsAoTN0MdvVXJLdAQv1UXDAS6nLBlL7PTCk"}
			repsonse_1 = requests.get(price_url, params=params, headers=headers)
			try:
				if repsonse_1.status_code == 200:
					# print(repsonse_1.json())
					resp = repsonse_1.json()["items"]
					# print(resp)
					if len(resp):
						my_dict["price_max"] = resp[0]["high"] 
						my_dict["price_avg"] = resp[0]["median"] 
						my_dict["price_min"] = resp[0]["low"] 
						my_dict['is_model_available'] = True
					else:
						my_dict["price_status"] = "no_data"
				else:
					my_dict["price_error"] = json.dumps(repsonse_1.text)
					my_dict["price_status"] = "failed"
			except Exception as e:
				my_dict["price_status"] = "exception"
				my_dict["price_error"] = json.dumps(e)
			response = requests.get(trend_url, params=params, headers=headers)
			try:
				if response.status_code == 200:
					resp = response.json()["items"]
					# print(resp)
					if len(resp):
						my_dict["prediction_max"] = resp[0]["high"] 
						my_dict["predicted_avg"] = resp[0]["median"] 
						my_dict["prediction_min"] = resp[0]["low"] 
						my_dict['is_model_available'] = True and my_dict['price_status'] == "success"
					else:
						my_dict["trend_status"] = "no_data"
				else:
					my_dict["trend_error"] = json.dumps(response.text)
					my_dict["trend_status"] = "failed"
			except Exception as e:
				my_dict["trend_status"] = "exception"
				my_dict["trend_error"] = json.dumps(e)
			data.append(my_dict)
			time.sleep(0.1)
			print(f"index completed {idx+1}")
			# if (idx > 200):
			# 	break
			# break

	with open("results_market.csv", "w") as f:
			field_names=['origin', 'destination','carrier', "search_class", "currency", "prediction_max", "predicted_avg", "prediction_min", "price_min", "price_avg", "price_max",  "price_status", "price_error", "trend_status", "trend_error", "is_model_available"]
			csv_Dict_Writer=csv.DictWriter(f,fieldnames=field_names,delimiter=',')
			
			csv_Dict_Writer.writeheader()
			
			for line in data:
				csv_Dict_Writer.writerow(line)

# def unique_markets():
# 	data = []
# 	my_dict = {}
# 	with open('model_files/Model_coefficients_carrier.csv','r') as csv_file:
# 		csv_Dict_reader=csv.DictReader(csv_file)
# 		for idx, line in enumerate(csv_Dict_reader):
# 			if line["type"] != "min":
# 				continue

# 			origin = line["origin"]
# 			carrier = line["carrier"]
# 			destination = line["destination"]
# 			search_class = line["search_class"]

# 			if f"{origin},{destination}" not in my_dict:
# 				my_dict[f"{origin},{destination}"] = ""

# 	print(my_dict.keys())		
# 	print(len(my_dict.keys()))
def unique_markets():
	data = []

	with open('results_market.csv','r') as csv_file:
		csv_Dict_reader=csv.DictReader(csv_file)
		df = pd.read_csv("model_files/results_market.csv")
		my_dict= {}
		for idx, line in enumerate(csv_Dict_reader):
			# if line["type"] != "min":
			# 	continue

			origin = line["origin"]
			destination = line["destination"]
			currency = line["currency"]
			is_model_available = line["is_model_available"]

			if is_model_available == "1" and "USD" in currency:
				filt = (df['origin'] == origin) & (df['search_class'] == "E") & (df['price_status'] == "success") & (df['trend_status'] == "success")
				new_df = df.loc[filt]
				my_dict[origin]= {"destination": list(new_df["destination"].unique()), "carrier": list(new_df["carrier"].unique())}
		print(json.dumps(my_dict, separators=(',', ':')))

check_resp()
# unique_markets()
