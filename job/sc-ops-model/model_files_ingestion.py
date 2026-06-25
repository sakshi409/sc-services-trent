import os
import json
import psycopg2
from pprint import pprint
from googleapiclient import discovery
from oauth2client.client import GoogleCredentials
from google.cloud import storage
# from google.oauth2 import service_account
import time
# from google.cloud import bigquery
from datetime import date,timedelta
import sys
import logging
import google.cloud.logging
from googleapiclient.errors import HttpError
import os
import pandas as pd
import argparse

client = google.cloud.logging.Client()
client.setup_logging()
client.logger("ingest_model_files")

project = os.getenv("GCLOUD_PROJECT", None) 
bucket_name = os.getenv("BUCKET_NAME", None) 
bucket_dir = os.getenv("BUCKET_DIR", None) 
bucket_mount_dir = f"/root/job/gcs_bucket/{bucket_dir}"

instance = os.getenv("INSTANCE", None) 
database = os.getenv("DATABASE", None) 
username = os.getenv("USERNAME", None) 
password = os.getenv("PASSWORD", None) 
host = os.getenv("HOST", None) 
port = os.getenv("PORT", None) 


# Table name
model_coefficients_table = "model_coefficients"
season_definition_table = "season_definition"

#File name
model_coeff_file_name = "Model_coefficients_carrier.csv"
season_definition_file_name = "Season_Definition.csv"

class dbConnect(object):
    def __init__(self):
        self.host = host
        self.port = port
        self.user = username
        self.password = password
        self.database = database

    def __enter__(self):
        self.conn = psycopg2.connect(database=database, user=username, password=password, host=host, port= port)
        # self.cursor = self.conn.cursor()
        return self.conn

    def __exit__(self, exc_class, exc, traceback):
        # self.conn.commit()
        self.conn.close()

def copyfunction(conn):
    try:
        file_list=os.listdir(f"{bucket_mount_dir}")
        

        #Creating a cursor object using the cursor() method
        cursor = conn.cursor()

        if file_list:
            logging.info("Started file copying")
            for filename in file_list:
                if filename==model_coeff_file_name:
                    csv_file = f"{bucket_mount_dir}/"+filename
                    file  = pd.read_csv(csv_file, sep=',')
                    file["version"] = version
                    file['run_id'] = None
                    file['is_deleted'] = False
                    file.rename(columns=({"(Intercept)":"Intercept"}),inplace=True)
                    file.to_csv("model_coeff.csv", index=False)                   
                    with open("model_coeff.csv", 'r') as f:                        
                        next(f)  # Skip the header row.
                        cursor.copy_from(f, 'model_coefficients', columns = ('carrier','origin','destination','search_class','type','Intercept','coefDate','coefDOW','coefDTD','v_season_1','v_season_2','v_season_3','v_season_4','v_season_5','dep_sin_1','dep_sin_2', 'dep_sin_3', 'dep_sin_4', 'dep_sin_5', 'dep_sin_6', 'dep_sin_7', 'dep_sin_8', 'dep_sin_9', 'dep_sin_10', 'dep_sin_11', 'dep_sin_12','dep_sin_13','dep_sin_14','dep_sin_15','dep_cos_1','dep_cos_2','dep_cos_3','dep_cos_4','dep_cos_5','dep_cos_6','dep_cos_7','dep_cos_8','dep_cos_9','dep_cos_10','dep_cos_11','dep_cos_12','dep_cos_13','dep_cos_14','dep_cos_15','dtd_sin_1','dtd_sin_2','dtd_sin_3','dtd_sin_4','dtd_sin_5','dtd_sin_6','dtd_sin_7','dtd_sin_8','dtd_sin_9','dtd_sin_10','dtd_sin_11','dtd_sin_12','dtd_sin_13','dtd_sin_14','dtd_sin_15','dtd_cos_1','dtd_cos_2','dtd_cos_3','dtd_cos_4','dtd_cos_5','dtd_cos_6','dtd_cos_7','dtd_cos_8','dtd_cos_9','dtd_cos_10','dtd_cos_11','dtd_cos_12','dtd_cos_13','dtd_cos_14','dtd_cos_15','version', 'run_id', 'is_deleted'), sep=',')
                        conn.commit()

                if filename==season_definition_file_name:
                    csv_file = f"{bucket_mount_dir}/"+filename
                    with open(csv_file, 'r') as f:                        
                        next(f)  # Skip the header row.
                        cursor.copy_from(f, season_definition_table, sep=',')                       
                        conn.commit()

                else:
                    continue
        
        else:
            print("No data present for this version")
            logging.critical("No data present for this version")
            conn.close()
            sys.exit()
        
    
    except FileNotFoundError as e:
        print('File does not exist')
        logging.critical(f"Data bucket for version {bucket_dir} does not exist")
        conn.close()
        sys.exit()

def main():
    with dbConnect() as conn:
        logging.info(f"Starting data inseration job for version {bucket_dir}")
        copyfunction(conn)
        
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('version', default=float(os.getenv("BUCKET_DIR", "1.0")))
    args = parser.parse_args()
    version = args.version
    main()