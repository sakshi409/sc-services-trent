import numpy as np
from datetime import date,datetime
# def data_scoring(origin : str,destination: str,carrier: str,cabin :str ,departure_date : date,observation_date: date):
import pandas as pd
import sqlalchemy
from sqlalchemy import func
from ..models.model_files import ModelCoeff
from typing import List, Dict, Optional

def data_scoring(departure_date,observation_date,temp1,seasonal):
    # print("f",model_coeff.head(2))
    departure_date = pd.to_datetime(departure_date)
    observation_date = pd.to_datetime(observation_date)

    param_sincos = 15
    Reference_date = pd.to_datetime('2022-05-31')

    #################### compute paramaters ###############################################################
    # day_of_week = {"Sunday" : 1,"Monday" : 2,"Tuesday" : 3,"Wednesday" : 4,"Thursday" : 5,"Friday" : 6,"Saturday" : 7}
    day_of_week = {"Monday" : 1,"Tuesday" : 2,"Wednesday" : 3,"Thursday" : 4,"Friday" : 5,"Saturday" : 6, "Sunday" : 7}
    day_name = departure_date.day_name() # dow computation (excel: inputs!B10)
    dow = day_of_week[day_name]

    DaysToDeparture = pd.to_numeric((departure_date-observation_date).days) # days to departure computation (excel:  inputs!B11)
    parameter_trend = pd.to_numeric((departure_date-Reference_date).days)/365.25 # trend (excel:  inputs!B13)
    parameter_DOW = pd.to_numeric(dow/7)   ## (excel:  inputs!B14)
    parameter_DTD = pd.to_numeric(DaysToDeparture/365.25) ## (excel:  inputs!B14)
    #print(dow,DaysToDeparture, parameter_trend, parameter_DOW, parameter_DTD)
    ############ find seasonal values ##################
    
    

    
    ####### sinus on departure date
    dep_sin = [np.sin(2*np.pi*x*(parameter_trend)) for x in range(1,param_sincos+1)]
    ####### cosinus on departure date
    dep_cos = [np.cos(2*np.pi*x*(parameter_trend)) for x in range(1,param_sincos+1)]
    ####### sinus on dtd
    dtd_sin = [np.sin(2*np.pi*x*DaysToDeparture/365.25) for x in range(1,param_sincos+1)]
    ####### cosinus on dtd
    dtd_cos = [np.cos(2*np.pi*x*DaysToDeparture/365.25) for x in range(1,param_sincos+1)]
    ######################## collect all values used to predict

    vector = np.array([parameter_trend,parameter_DOW,parameter_DTD] + seasonal + dep_sin + dep_cos + dtd_sin + dtd_cos)

    #######################  prediction
    # price_list = ['min','avg','max']
    # price_dict = {}
    # temp=temp_coeff.copy()
    # temp = temp[temp["type"]== price_type]
    price_dict ={}
    values_list = []

    for key in temp1:
        temp = temp1[key]

        if temp is not None:
            #coeff = temp.drop(columns=['carrier','origin','destination','search_class','type']).iloc[0,:].values
            # delete_columns=['carrier','origin','destination','search_class','type']
            vector_intercept = temp[0]
            vector_coeff = np.array(temp[1:])
            price_log = float(vector_intercept) + np.sum(np.multiply(vector,vector_coeff))
            price = np.exp(price_log) 
            price_dict[key] = price
            values_list.append(price_dict[key])
    corrected_pred = {}
    if price_dict and price_dict["min"] and price_dict["max"] and price_dict["avg"]:
        average = sum(values_list) - min(price_dict["min"], price_dict["max"], price_dict["avg"]) - max(price_dict["min"], price_dict["avg"], price_dict["max"])
        minimum = min(price_dict["min"], price_dict["max"], price_dict["avg"])
        maximum = max(price_dict["min"], price_dict["max"], price_dict["avg"])
        corrected_pred["avg"] = average
        corrected_pred["min"] = minimum
        corrected_pred["max"] = maximum
    return corrected_pred
# temp=data_scoring("JFK","SYD",None,"E" ,2022-12-12,2022-12-10)
# print("t",temp)
if __name__ == "__main__":
    # print("JFK", "LHR", ['B6'] ,[<SearchClassEnum.BUSINESS: 'B'>], 2022-12-12 2022-11-24)
    print(data_scoring("JFK","LHR",'B6',"B" ,"2022-12-12","2022-12-10"))
    ##################### model inputs ########################################
    Orig = 'JFK'  # (excel: inputs!B2)
    Dest = 'LHR'  # (excel: inputs!B3)
    car = 'B6'  # (excel: inputs!B4)
    Cab = 'B'  # (excel: inputs!B4)
    Departure_date = '2023-01-11'  # (excel: inputs!B6)
    Observation_date = '2022-11-30'  # (excel: inputs!B7)
    # prices = data_scoring(Orig, Dest, car, Cab, Departure_date, Observation_date)
    # print(prices)


def model_version_logic(db, origin, destination, model_version, airline, search_class):
    modelversion_column=[func.max(ModelCoeff.version).label("version")]
    modelvesrion_query=db.query( *modelversion_column).filter(
        ModelCoeff.origin==origin,
        ModelCoeff.destination==destination,
        ModelCoeff.is_deleted == False,
        ModelCoeff.search_class.in_(search_class)
        )
     
    if airline and len(airline) == 1:
        modelvesrion_query = modelvesrion_query.filter(ModelCoeff.carrier.in_(airline))
    vers = modelvesrion_query.first()

    if model_version and vers[0] and model_version <= vers[0]:
        model_version = model_version
    else:
        model_version = vers[0]

    return model_version

def model_version_logic_new(
    db,
    origin: str,
    destination: str,
    airline_list: List[str],
    search_class: List[str]
) -> Dict[str, Optional[float]]:
    if not airline_list:
        return {}
    results = (
        db.query(ModelCoeff.carrier, func.max(ModelCoeff.version).label("version"))
        .filter(
            ModelCoeff.origin == origin,
            ModelCoeff.destination == destination,
            ModelCoeff.carrier.in_(airline_list),
            ModelCoeff.is_deleted == False,
            ModelCoeff.search_class.in_(search_class),
        )
        .group_by(ModelCoeff.carrier)
        .all()
    )
    return {carrier: version for carrier, version in results}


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