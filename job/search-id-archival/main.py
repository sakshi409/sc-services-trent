import json
import psycopg2
from pprint import pprint
from googleapiclient import discovery
from oauth2client.client import GoogleCredentials
from google.cloud import storage
from google.oauth2 import service_account
from datetime import date
import time
import os
import logging
import google.cloud.logging
import sys

client = google.cloud.logging.Client()
client.setup_logging()
client.logger("search_data_archival")

project = os.getenv("GCLOUD_PROJECT", None)
bucket_name = os.getenv("BUCKET_NAME", None) 
instance = os.getenv("INSTANCE", None) 
database = os.getenv("DATABASE", None) 
username = os.getenv("USERNAME", None) 
password = os.getenv("PASSWORD", None) 
host = os.getenv("HOST", None) 
port = os.getenv("PORT", None) 
threshold = 15 # in days

date = str(date.today())
table_list = ["scfi_price_response","scfi_score_response ","scfi_trend_response ","scfi_trend_summary_response ","search_request"]
response_list = ["scfi_price_response","scfi_score_response ","scfi_trend_response ","scfi_trend_summary_response "]
search_table = "search_request"

# service_acc_file = "C:/Users/priyanshu/Downloads/sc-primaryworkspace-b06f147c3431.json"

credentials = GoogleCredentials.get_application_default()
service = discovery.build('sqladmin', 'v1beta4', credentials=credentials)

# credentials = service_account.Credentials.from_service_account_file(service_acc_file, scopes=['https://www.googleapis.com/auth/cloud-platform'])
# service = discovery.build('sqladmin', 'v1beta4', credentials=credentials)

def request_data_export(table, file_name):
    try:

        instances_export_request_body = {
        "exportContext":
        {
            "fileType": "csv",
            "uri": f"gs://{bucket_name}/{date}/{table}/{file_name}.gz",
            "databases": [database],
            "offload": False,
            "csvExportOptions":
            {
                "selectQuery": f"select * from {table} where departure_date < date(NOW())",
                # "escapeCharacter": "escape_character",
                # "quoteCharacter": "quote_character",
                # "fieldsTerminatedBy": "fields_terminated_by",
                # "linesTerminatedBy": "lines_terminated_by"
            }
        }
        }
        
        request = service.instances().export(project=project, instance=instance, body=instances_export_request_body)
        response = request.execute()

        operation_id = response["name"]
        status = "PENDING"
        request = service.operations().get(project=project, operation=operation_id) 
        
        while status == "PENDING" or status == "RUNNING":
            response = request.execute()
            if status != response["status"]:
                print("Status Changed to {}".format(response["status"]))
            status = response["status"]
            time.sleep(5)
    
    except Exception as e:
        print(e)
        logging.critical("FAILED data transfer job in Cloud SQl from DB to GCS...... \n ERROR : " + str(e))
        sys.exit()
    logging.info(f"Data exported from {table}")

def response_data_export(table, file_name):
    try:

        instances_export_request_body = {
        "exportContext":
        {
            "fileType": "csv",
            "uri": f"gs://{bucket_name}/{date}/{table}/{file_name}.gz",
            "databases": [database],
            "offload": False,
            "csvExportOptions":
            {
                "selectQuery": f"select * from {table} where search_id IN (select id from search_request where departure_date < date(NOW()))",
                # "escapeCharacter": "escape_character",
                # "quoteCharacter": "quote_character",
                # "fieldsTerminatedBy": "fields_terminated_by",
                # "linesTerminatedBy": "lines_terminated_by"
            }
        }
        }
        
        request = service.instances().export(project=project, instance=instance, body=instances_export_request_body)
        response = request.execute()

        operation_id = response["name"]
        status = "PENDING"
        request = service.operations().get(project=project, operation=operation_id) 
        
        while status == "PENDING" or status == "RUNNING":
            response = request.execute()
            if status != response["status"]:
                print("Status Changed to {}".format(response["status"]))
            status = response["status"]
            time.sleep(5)
    
    except Exception as e:
        print(e)
        logging.critical("FAILED data transfer job in Cloud SQl from DB to GCS...... \n ERROR : " + str(e))
        sys.exit()
    logging.info(f"Data exported from {table}")

def response_data_delete(table):
    #Establishing the connection
    try:
        conn = psycopg2.connect(database=database, user=username, password=password, host=host, port= port)
        #Creating a cursor object using the cursor() method
        cursor = conn.cursor()

        sql = f"DELETE FROM {table} where search_id IN (select id from search_request where departure_date < date(NOW()))"
        cursor.execute(sql)
        print(f"data from {table} deleted Successfully........")
        conn.commit()
        conn.close()
    except Exception as e:
        print(e)
        logging.critical("FAILED data delete job from db...... \n ERROR : " + str(e))
        sys.exit()

def request_data_delete(table):
    #Establishing the connection
    try:
        conn = psycopg2.connect(database=database, user=username, password=password, host=host, port= port)
        #Creating a cursor object using the cursor() method
        cursor = conn.cursor()

        sql = f"DELETE FROM {table} where departure_date < date(NOW())"
        cursor.execute(sql)
        print(f"data from {table} deleted Successfully........")
        conn.commit()
        conn.close()
    except Exception as e:
        print(e)
        logging.critical("FAILED data delete job from db...... \n ERROR : " + str(e))
        sys.exit()


def main():
    logging.info(f"Starting Search ID Archival Job on {date}")

    logging.info(f"Starting Data Export Job for table {search_table}")
    file_name = date+"_"+search_table
    request_data_export(search_table, file_name)
    for table in response_list:
        file_name = date+"_"+table
        logging.info(f"Starting Data Export Job for table {table}")
        response_data_export(table, file_name)
    for table in response_list:
        logging.info(f"Starting Data Delete Job for table {table}")
        response_data_delete(table)
    logging.info(f"Starting Data Delete Job for table {search_table}")
    request_data_delete(search_table)

    
if __name__ == "__main__":
    main()

    

