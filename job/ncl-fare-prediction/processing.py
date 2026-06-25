
import requests
import csv
from datetime import date, timedelta, datetime
import json
import pandas as pd
import sys
import numpy as np

search_class_mapping = {
    "Y": "E",
    "W": "P",
    "J": "B",
    "F": "F"
}


def check_resp(API_BASE_URL, df):
    data = []
    my_dict = {}
    base_url = API_BASE_URL
    price_url = f"{base_url}/api/v1/scfi/price/"
    trend_url = f"{base_url}/api/v1/scfi/trend/"
    output_format = "%Y-%m-%d"
    headers = {"user-id": "ncl-request"}
    
    for idx, line in df.iterrows():
        origin = line["ORIG"]
        destination = line["DEST"]
        departure_date = line["ARRIVE_BY_DATE"]
        return_date = line["RET_DATE"]
        agg_level = "airline"
        search_class = search_class_mapping[line["CABIN_REQ"]] if line["CABIN_REQ"] in search_class_mapping else "E"
        carrier = line["OUT_CARRIER"]
        carrier = str(carrier)
        if carrier == "nan":
          carrier = line["PREF_CARRIERS"]
        airline=''

        
        departure_date = datetime.strptime(departure_date, output_format).date()-timedelta(days=1)
        return_date = datetime.strptime(return_date, output_format).date()
        carrier = [x.strip() for x in carrier.split(',')]

        params = {
            "origin": origin,
            "destination": destination,
            "departureDate": departure_date,
            "airline": carrier,
            "searchClass": search_class,
            "aggregate": agg_level,
            "returnedDate": return_date,  
            }


        my_dict = {
            "origin": origin,
            "destination": destination,
            "search_class": search_class,
            "PREDICTED_FARE": None,
            "PREDICTION_AVG": None,
            "PREDICTION_HIGH":None,
            "RECOMMENDED_BKG_DT": None,
            "CURRENT_LOWEST_FARE": None,
            "PREDICTION_AVAILABLE": False,
            "RECOMMENDED_CARRIER": None,
            "TREND_API_STATUS_CODE": None,
            "TREND_API_RESPONSE": None,
            "PRICE_API_STATUS_CODE": None,
            "PRICE_API_RESPONSE": None
        }

        if line["VALIDATED"] == True:
            response = requests.get(trend_url, params=params, headers=headers)
            my_dict["TREND_API_STATUS_CODE"] = response.status_code

            try:
                if response.status_code == 200 and len(response.json()["items"]):
                    resp = response.json()["items"]
                    low_price = sys.maxsize
                    bound = (departure_date - date.today())

                    for i in resp:
                        if i.get("low")<low_price:
                            low_price = i.get("low")
                            avg_price = i.get("median")
                            high_price = i.get("high")
                            bound = i.get("outboundDTD")
                            airline = i.get("airline") 


                    if low_price != sys.maxsize:
                        my_dict["PREDICTED_FARE"] = low_price
                        my_dict["PREDICTION_AVG"] = avg_price
                        my_dict["PREDICTION_HIGH"] = high_price
                        my_dict["PREDICTION_AVAILABLE"] = True
                        my_dict["RECOMMENDED_BKG_DT"] = departure_date - timedelta(days =+ bound)
                        my_dict["RECOMMENDED_CARRIER"] = airline
                        my_dict["TREND_API_RESPONSE"] = response.text if response.text else None

                else:
                    my_dict["PREDICTED_FARE"] = None
                    my_dict["PREDICTION_AVG"] = None
                    my_dict["PREDICTION_HIGH"] = None
                    my_dict["RECOMMENDED_BKG_DT"] = None
                    my_dict["CURRENT_LOWEST_FARE"] = None
                    my_dict["PREDICTION_AVAILABLE"] = False
                    my_dict["RECOMMENDED_CARRIER"] = None
                    my_dict["TREND_API_RESPONSE"] = response.text if response.text else None


            except Exception as e:
                my_dict["PREDICTED_FARE"] = None
                my_dict["PREDICTION_AVG"] = None
                my_dict["PREDICTION_HIGH"] = None
                my_dict["RECOMMENDED_BKG_DT"] = None
                my_dict["CURRENT_LOWEST_FARE"] = None
                my_dict["PREDICTION_AVAILABLE"] = False
                my_dict["RECOMMENDED_CARRIER"] = None
                my_dict["TREND_API_RESPONSE"] = e
                
            params_price = {
            "origin": origin,
            "destination": destination,
            "departureDate": departure_date,
            "airline": airline,
            "searchClass": search_class,
            "aggregate": agg_level,
            "returnedDate": return_date,  

            }
            response_price = requests.get(price_url, params=params_price, headers=headers)
            my_dict["PRICE_API_STATUS_CODE"] = response_price.status_code
            
        else:
            my_dict["PREDICTED_FARE"] = None
            my_dict["PREDICTION_AVG"] = None
            my_dict["PREDICTION_HIGH"] = None
            my_dict["RECOMMENDED_BKG_DT"] = None
            my_dict["CURRENT_LOWEST_FARE"] = None
            my_dict["PREDICTION_AVAILABLE"] = False
            my_dict["RECOMMENDED_CARRIER"] = None
            my_dict["TREND_API_STATUS_CODE"] = None
            my_dict["TREND_API_RESPONSE"] = None
            my_dict["PRICE_API_STATUS_CODE"] = None
            my_dict["PRICE_API_RESPONSE"] = None
        
            
        try:
            if response_price.status_code == 200 and len(response_price.json()["items"]):
                resp = response_price.json()["items"]
                if len(resp):
                    CURRENT_LOWEST_FARE = resp[0].get("low")
                else:
                    CURRENT_LOWEST_FARE = None
                my_dict["CURRENT_LOWEST_FARE"] = CURRENT_LOWEST_FARE
                my_dict["PRICE_API_RESPONSE"] = response.text if response.text else None
                
            else:
                my_dict["CURRENT_LOWEST_FARE"] = None
                my_dict["PRICE_API_RESPONSE"] = response.text if response.text else None


        except Exception as e:
            my_dict["CURRENT_LOWEST_FARE"] = None
            my_dict["PRICE_API_RESPONSE"] = e
            
        data.append(my_dict)

    df1 = pd.DataFrame(data)
    df_output = pd.concat([df,df1], axis=1)
    df_final = df_output.drop(columns = ['origin', 'destination', 'search_class'])
    df_final['CURRENT_FARE_BELOW_BUDGET'] = np.select([df_final['CURRENT_LOWEST_FARE']> df_final['BUDGET_PP'],df_final['CURRENT_LOWEST_FARE'] < df_final['BUDGET_PP']],["N", "Y"],default = None)
    return df_final