import os
import json
import psycopg2
import codecs
import pandas as pd
from sqlalchemy import create_engine
import urllib
project = "sc-primaryworkspace"
bucket_name = "sc-ops-models"
bucket_folder = "3.0"

#DB config
instance = "sc-ops-db"
database = "sc-services"
username = "drupal_user"
password = "Drupal@123"
# host = "192.168.77.3"
# port = "5432"
host ="127.0.0.1"
port = "3308"

file_path = "/Users/kushagra/Downloads/final_model_coefficients.csv"

def copyy():
    engine = create_engine(f'postgresql://{username}:{urllib.parse.quote_plus(password)}@{host}:{port}/{database}')
    # conn = psycopg2.connect(database=database, user=username, password=password, host=host, port= port)
    # cursor = conn.cursor()
        

    file  = pd.read_csv(file_path, sep=',')
    file["version"] = bucket_folder
    file['run_id'] = None
    file['is_deleted'] = False
    file.rename(columns=({"(Intercept)":"Intercept"}),inplace=True)
    file.to_sql('model_coefficients', engine,if_exists='append', index=False)
    # file.to_sql('model_coefficients', conn, if_exists='replace', index = False)
    # file.to_csv("model_coeff.csv", index=False)
    # with open("model_coeff.csv", 'r') as f:    
    #     next(f)  # Skip the header row.
    #     cursor.copy_from(f, 'model_coefficients', columns = ('carrier','origin','destination','search_class','is_one_way','currency','type','Intercept','coefDate','coefDOW','coefDTD','v_season_1','v_season_2','v_season_3','v_season_4','v_season_5','dep_sin_1','dep_sin_2', 'dep_sin_3', 'dep_sin_4', 'dep_sin_5', 'dep_sin_6', 'dep_sin_7', 'dep_sin_8', 'dep_sin_9', 'dep_sin_10', 'dep_sin_11', 'dep_sin_12','dep_sin_13','dep_sin_14','dep_sin_15','dep_cos_1','dep_cos_2','dep_cos_3','dep_cos_4','dep_cos_5','dep_cos_6','dep_cos_7','dep_cos_8','dep_cos_9','dep_cos_10','dep_cos_11','dep_cos_12','dep_cos_13','dep_cos_14','dep_cos_15','dtd_sin_1','dtd_sin_2','dtd_sin_3','dtd_sin_4','dtd_sin_5','dtd_sin_6','dtd_sin_7','dtd_sin_8','dtd_sin_9','dtd_sin_10','dtd_sin_11','dtd_sin_12','dtd_sin_13','dtd_sin_14','dtd_sin_15','dtd_cos_1','dtd_cos_2','dtd_cos_3','dtd_cos_4','dtd_cos_5','dtd_cos_6','dtd_cos_7','dtd_cos_8','dtd_cos_9','dtd_cos_10','dtd_cos_11','dtd_cos_12','dtd_cos_13','dtd_cos_14','dtd_cos_15','version', 'run_id', 'is_deleted'), sep=',')
    
    #     print ("data copied")
   


    # conn.commit()
    # conn.close()                

copyy()