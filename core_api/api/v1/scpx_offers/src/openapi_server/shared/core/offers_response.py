from openapi_server.shared.core.trend_logic import trend_response
from dateutil.relativedelta import relativedelta
from datetime import date
import sys, math
# from google.cloud import secretmanager
import json
import os

def get_fee(tiers, value):
	# return 0
	for tier in tiers:
		value >= tier["start"] and not tier["upto"]
		if value >= tier["start"] and not tier["upto"]:
			return tier["fee"]
		elif  value >= tier["start"] and value <= tier["upto"]:
			return tier["fee"]
		
def org_dest_country(origin_new, destination_new, origin, destination, logger, HTTPException):
	try:
		origin_country = origin_new[origin]["country"]
		destination_country = destination_new[destination]["country"]
		return origin_country, destination_country
	
	except Exception as e:
		logger.error(f"Origin (or) Destination does not match {e}")
		raise HTTPException(422, "UNPROCESSABLE ENTITY.")
	
def premiumx_quotation_config_data(data, logger, HTTPException):
	try:
		origin_new =  json.loads(data["origin_new"]["defaultValue"]["value"]) 
		destination_new =  json.loads(data["destination_new"]["defaultValue"]["value"])
		premiumx_quotation_config = json.loads(data["premiumx_quotation_config"]["defaultValue"]["value"]) 
		

		return origin_new, destination_new, premiumx_quotation_config
	
	except Exception as e:
		logger.error(f"Key is missing for values to get the remote config {e}.")
		raise HTTPException(422, "UNPROCESSABLE ENTITY.")
	
def offer_calculations(premiumx_quotation_config, flight_type, departure_date, trend, travellers_count, payment_type):
	surcharge_fee = premiumx_quotation_config["surcharge_fee"]
	platform_fee_tier = premiumx_quotation_config["platform_fee_tier"]
	finalize_itinerary_period_days = premiumx_quotation_config["finalize_itinerary_period_days"][flight_type]
	change_itinerary_period_days = premiumx_quotation_config["change_itinerary_period_days"][flight_type]
	min_number_instalment_period = premiumx_quotation_config["min_number_instalment_period"][flight_type]
	finalize_payment_period_days = premiumx_quotation_config["finalize_payment_period_days"][flight_type]
	reminder_days_before_buy_date = premiumx_quotation_config["reminder_days_before_buy_date"][flight_type]

	low_price = sys.maxsize
	rem_departure_days = (departure_date - date.today()).days
	bound_days = (finalize_itinerary_period_days + change_itinerary_period_days)
	upper_bound = rem_departure_days - bound_days
	lower_bound = finalize_payment_period_days
	if payment_type == "installments":
		lower_bound += (min_number_instalment_period * 30)

	for price in range(lower_bound, upper_bound+1):
		if trend["items"][0]['data'][price]["predictionMin"] < low_price:
			low_price = trend["items"][0]['data'][price]["predictionMin"]
			buyDate = trend["items"][0]['data'][price]["outboundDTD"]
	currency = trend["items"][0]["currency"]

	max_price = 0
	for price in trend["items"][0]['data']:
		if price.get("predictionMin") > max_price:
			max_price = price.get("predictionMin")

	diff = max_price - low_price 
	quote_base = low_price + (diff * surcharge_fee)
	buyDate = departure_date - relativedelta(days = buyDate)
	plat_form_fee = get_fee(platform_fee_tier, low_price)
	quote_price = quote_base + (quote_base * plat_form_fee)
	total_amount = quote_price * travellers_count

	
	days_range = departure_date - relativedelta(days=(bound_days-1))
	diff_date = (days_range - buyDate).days
	
	range_date_min = 0
	if diff_date <= 3:
		range_date_min = 3 - diff_date
	min_date = buyDate - relativedelta(days = (3 + range_date_min))
	max_date = buyDate + relativedelta(days = (3 - range_date_min))
	buyDateRange = {"minDate": min_date, "maxDate": max_date}
	reminder_date = buyDate - relativedelta(days = reminder_days_before_buy_date)
		
	days_from_buy_to_dep = (departure_date - buyDate).days
	total_amount = round(total_amount, 2)

	return total_amount,buyDate,buyDateRange, days_from_buy_to_dep,reminder_date,quote_base,quote_price, surcharge_fee, plat_form_fee, currency


def offers_response(origin, destination, departure_date, return_date, search_class, min_stops, max_stops, locale, db, params, user_id, travellers_count, project_id, data, HTTPException, logger):
	
	model_version = None
	agg_level = "market"
	airline = None
	include_summary = False
	re_calculate = False

	if travellers_count is None:
		travellers_count = 1

	is_one_way = True
	if departure_date and return_date:
		is_one_way = False

	trend = trend_response(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, re_calculate, locale, db, params, user_id)
	if trend["items"] == []:
		return trend["items"]
	
	origin_new, destination_new, premiumx_quotation_config = premiumx_quotation_config_data(data, logger, HTTPException)
	origin_country, destination_country = org_dest_country(origin_new, destination_new, origin, destination, logger, HTTPException)
	if origin_country == destination_country:
		flight_type = "domestic"
	else:
		flight_type = "international"
	
	instalment_options = []
	total_amount,buyDate,buyDateRange, days_from_buy_to_dep,reminder_date,quote_base,quote_price, surcharge_fee, plat_form_fee, currency = offer_calculations(premiumx_quotation_config, flight_type, departure_date, trend, travellers_count, payment_type="full_payment")
	instalment_options.append({"duration": 1, "amount": total_amount, "buyDate": buyDate, "buyDateRange": buyDateRange, 
							"daysFromBuyToDep": days_from_buy_to_dep, "reminderDate": reminder_date, "quoteBase": round(quote_base,2) * travellers_count, "quotePrice": round(quote_price,2) * travellers_count, "additional": 0})
	
	total_amount,buyDate,buyDateRange, days_from_buy_to_dep,reminder_date,quote_base,quote_price, surcharge_fee, plat_form_fee, currency = offer_calculations(premiumx_quotation_config, flight_type, departure_date, trend, travellers_count, payment_type="installments")
	months = ((buyDate.year - (date.today()).year)*12) + (buyDate.month - date.today().month)
	
	if months > 2:
		count = 0
		months_list = set()
		while count < 3 and count < months:
			count += 1
			month = math.ceil(months/count)
			months_list.add(month)
			
		
		for month in months_list:
			if month == 1:
				continue
			amount = round((total_amount/month),2)
			instalment_options.append({"duration": month, "amount": amount, "buyDate": buyDate, "buyDateRange": buyDateRange, 
							"daysFromBuyToDep": days_from_buy_to_dep, "reminderDate": reminder_date, "quoteBase": round(quote_base,2) * travellers_count, "quotePrice": round(quote_price,2) * travellers_count, "additional": round(((amount * month) -  total_amount),2)})

		new_dict = {
			"surchargeFee": surcharge_fee,
			"platformFee": plat_form_fee,
			"instalmentOptions": instalment_options,
			"departureDate": departure_date, 
			"returnedDate": return_date, 
			"currency": currency,
			"dateOfRequest": date.today()
		}
		
	else:
		new_dict = {
			"surchargeFee": surcharge_fee,
			"platformFee": plat_form_fee,
			"instalmentOptions": instalment_options,
			"departureDate": departure_date, 
			"returnedDate": return_date, 
			"currency": currency,
			"dateOfRequest": date.today()
		}

	return new_dict
	
