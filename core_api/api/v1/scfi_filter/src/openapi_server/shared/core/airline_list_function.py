from ..models.model_files import ModelCoeff

def fetch_airline_list(db, origin, destination, search_class,is_one_way,model_version=None):
    airline_column=[ModelCoeff.carrier.label("carrier")]
    airline_query=db.query( *airline_column).filter(
        ModelCoeff.origin==origin,
        ModelCoeff.destination==destination,
		ModelCoeff.search_class.in_(search_class),
        ModelCoeff.is_one_way==is_one_way,
        # ModelCoeff.currency=="USD",
        ModelCoeff.is_deleted == False
		)
    # Add model_version filter if it is not None
    if model_version is not None:
        airline_query = airline_query.filter(ModelCoeff.version == model_version)
    
    airline_query=airline_query.group_by(ModelCoeff.search_class)
    airline_query=airline_query.group_by(ModelCoeff.carrier)
    airline_result=airline_query.distinct().all()
    airline_list=[]
    for i in airline_result:
        airline_list.append(i[0])
    return airline_list


def airline_list_intersection(airline, airline_list_model):  
   return list(set(airline) & set(airline_list_model))  


# import pandas as pd

# def fetch_airline_list(df, origin,destination, search_class):

#     filt = (df['search_class'].isin(search_class)) & (df['origin'] == origin) & (df['destination'] == destination)
#     df = df[filt]['carrier'].unique()
    
#     return list(df)

# origin = input("Enter [Origin: ")
# destination = input("Enter Destination: ")
# search_class = list(input("Enter search class: "))
# airline_list = fetch_airline_list(origin, destination, search_class)

# airline = ["AA","B6","UA","DL"]
# airline_list_model = ["CC","CB"]



# print(airline_list_intersection(airline, airline_list_model))  





