# import json
import psycopg2
# from pprint import pprint
# from googleapiclient import discovery
# from oauth2client.client import GoogleCredentials
from google.cloud import storage
# from google.oauth2 import service_account
# import time
from google.cloud import bigquery
from datetime import timedelta, date, datetime
import sys
import logging
import google.cloud.logging
# from googleapiclient.errors import HttpError
import os
import gzip
import argparse

environment = os.getenv("ENVIRONMENT", None)
if environment == "staging":
	from environments.staging import (
                    BUCKET_DIR,
                    DATABASE,
                    HOST,
                    PORT
					)
elif environment == "production":
	from environments.production import (
                    BUCKET_DIR,
                    DATABASE,
                    HOST,
                    PORT
	                )
else:
	from environments.develop import (
                    BUCKET_DIR,
                    DATABASE,
                    HOST,
                    PORT
					)

client = google.cloud.logging.Client()
client.setup_logging()
client.logger("ingest_price_data")

storage_client = storage.Client()
# project = os.getenv("GCLOUD_PROJECT", None) 
# bucket_name = os.getenv("BUCKET_NAME", None) 
# bucket_dir = os.getenv("BUCKET_DIR", None) 
bucket_mount_dir = f"/app/gcs_bucket/{BUCKET_DIR}"

# prev_date = date.today()
# prev_date = "2022-11-24"

#DB config
# instance = os.getenv("INSTANCE", None) 
# database = os.getenv("DATABASE", None) 
username = os.getenv("USERNAME", None) 
password = os.getenv("PASSWORD", None) 
# host = os.getenv("HOST", None) 
# port = os.getenv("PORT", None) 

#DB metadata
main_table = os.getenv("MAIN_TABLE", None) 
temp_table = os.getenv("TEMP_TABLE", None)
bucket = os.getenv("BUCKET_NAME", None)



class dbConnect(object):
    def __init__(self):
        self.host = HOST
        self.port = PORT
        self.user = username
        self.password = password
        self.database = DATABASE

    def __enter__(self):
        self.conn = psycopg2.connect(database=DATABASE, user=username, password=password, host=HOST, port= PORT)
        # self.cursor = self.conn.cursor()
        return self.conn

    def __exit__(self, exc_class, exc, traceback):
        # self.conn.commit()
        self.conn.close()
        
def run_bigquery_query(curr_date):
    try:
        # Create a BigQuery client
        logging.info(f"Starting BQ Export....for {curr_date}")
        client = bigquery.Client(project='seatcash-prod')
        logging.info("Started Bigquery Data Dump to Dev GCS Buckets")
        query = f"""
                    WITH filtered_data AS (
                      SELECT 
                          DISTINCT(f.id) id,
                          CONCAT(f.origin, f.destination, f.carrier, f.outbound_departure_date, f.observation_date, f.search_class, f.is_one_way, f.currency) key_id,
                          f.observation_date,
                          f.origin,
                          f.destination,
                          f.is_one_way,
                          CASE
                              WHEN LENGTH(f.outbound_travel_stop_over) = 0 THEN 0
                              WHEN LENGTH(f.outbound_travel_stop_over) - LENGTH(REPLACE(f.outbound_travel_stop_over, ",", "")) = 0 THEN 1
                              WHEN LENGTH(f.outbound_travel_stop_over) - LENGTH(REPLACE(f.outbound_travel_stop_over, ",", "")) = 1 THEN 2
                          END 
                          outbound_stop_over_count,
                          CASE
                              WHEN LENGTH(f.inbound_travel_stop_over) = 0 THEN 0
                              WHEN LENGTH(f.inbound_travel_stop_over) - LENGTH(REPLACE(f.inbound_travel_stop_over, ",", "")) = 0 THEN 1
                              WHEN LENGTH(f.inbound_travel_stop_over) - LENGTH(REPLACE(f.inbound_travel_stop_over, ",", "")) = 1 THEN 2
                          END 
                          inbound_stop_over_count,
                          f.carrier,
                          f.outbound_departure_date,
                          f.inbound_departure_date,
                          f.price_inc,
                          f.currency,
                          f.search_class
                      FROM `sc_analytics.infare` f
                      LEFT JOIN `sc_analytics.dim_origin_destination` d
                      ON f.origin = d.origin AND f.destination = d.destination
                      WHERE f.observation_date = '{curr_date}'
                      AND f.outbound_departure_date >= CURRENT_DATE()
                      AND f.currency = 'USD'
                      AND f.price_inc >= 9.99
                      AND (
                          (f.search_class = 'B' AND f.price_inc <= 49999)
                          OR (f.search_class = 'E' AND f.price_inc <= 4999)
                          OR (f.search_class = 'F' AND d.is_international = TRUE AND f.price_inc <= 99999)
                          OR (f.search_class = 'F' AND d.is_international = FALSE AND f.price_inc <= 9999)
                          OR (f.search_class = 'P' AND f.price_inc <= 19999)
                      )
                  ),
                  fare_stats AS (
                      SELECT
                          *,
                          COUNT(price_inc) OVER(PARTITION BY key_id) AS total_fares,
                          PERCENT_RANK() OVER(PARTITION BY key_id ORDER BY price_inc) * 100 AS percentile_rank
                      FROM filtered_data
                  ),
                  calculated_fares AS (
                      SELECT
                          *,
                          CASE 
                              WHEN total_fares >= 10 THEN (SELECT AVG(price_inc) FROM fare_stats fs WHERE fs.key_id = fare_stats.key_id AND fs.percentile_rank <= 5)
                              ELSE MIN(price_inc) OVER(PARTITION BY key_id) + 1.99
                          END AS price_min,
                          CASE 
                              WHEN total_fares >= 10 THEN COALESCE((SELECT AVG(price_inc) FROM fare_stats fs WHERE fs.key_id = fare_stats.key_id AND fs.percentile_rank BETWEEN 6 AND 94), AVG(price_inc) OVER(PARTITION BY key_id))
                              ELSE AVG(price_inc) OVER(PARTITION BY key_id)
                          END AS price_avg,
                          CASE
                              WHEN total_fares >= 10 THEN COALESCE((SELECT AVG(price_inc) FROM fare_stats fs WHERE fs.key_id = fare_stats.key_id AND fs.percentile_rank >= 95), MAX(price_inc) OVER(PARTITION BY key_id) + 1.99)
                              ELSE MAX(price_inc) OVER(PARTITION BY key_id) + 1.99
                          END AS price_max
                      FROM fare_stats
                  ),
                  infare_refresh_new AS (
                      SELECT MAX(id) id,
                          observation_date,
                          origin,
                          destination,
                          is_one_way,
                          ARRAY_AGG(DISTINCT outbound_stop_over_count) outbound_stop_over_count_list,
                          ARRAY_AGG(DISTINCT inbound_stop_over_count) inbound_stop_over_count_list,
                          carrier,
                          outbound_departure_date,
                          inbound_departure_date,
                          currency,
                          search_class,
                          MAX(price_min) price_min,
                          MAX(price_avg) price_avg,
                          MAX(price_max) price_max,
                          COUNT(*) num_of_flights
                      FROM calculated_fares
                      group by 2,3,4,5,8,9,10,11,12),


                  infare_refresh_final as (
                      select  MAX(id) id,
                      observation_date,
                      origin,
                      destination,
                      is_one_way,
                      REPLACE(Replace(FORMAT("%T", ARRAY_CONCAT_AGG(outbound_stop_over_count_list)),'[','{{'),']','}}') outbound_stop_over_count_list,
                      REPLACE(Replace(FORMAT("%T", ARRAY_CONCAT_AGG(inbound_stop_over_count_list)),'[','{{'),']','}}') inbound_stop_over_count_list,
                      carrier,
                      outbound_departure_date,
                      inbound_departure_date,
                      currency,
                      search_class,
                      MAX(price_min) price_min,
                      MAX(price_avg) price_avg,
                      MAX(price_max) price_max,
                      MAX(num_of_flights) num_of_flights
                      from infare_refresh_new
                      group by 2,3,4,5,8,9,10,11,12
                      order by 2,3,4,5,8,9,10,11,12)

                  select
                      id,
                      concat( origin ,"_",  destination ,"_", carrier, "_",   search_class, "_",  is_one_way , "_",  currency, "_", outbound_departure_date, "_",   COALESCE(CAST(inbound_departure_date as string),"null")) airline_key,
                      observation_date,
                      origin,
                      destination,
                      is_one_way,
                      outbound_stop_over_count_list,
                      inbound_stop_over_count_list,
                      carrier,
                      outbound_departure_date,
                      inbound_departure_date,
                      currency,
                      search_class,
                      price_min,
                      price_avg,
                      price_max,
                      num_of_flights
                  from infare_refresh_final;
        """
        # Run the query
        query_job = client.query(query)
        results_df = query_job.result().to_dataframe()
        logging.info(f"Bigquery Data DataFrame: Completed")
        text_data = results_df.to_csv(sep='|', index=False, header=False)
        gzipped_data = gzip.compress(text_data.encode())
        bucket_main = storage_client.bucket(bucket)
        blob = bucket_main.blob(f'infare_optimized_schema/{curr_date}/infare_price.gz')
        blob.metadata = {'Content-Type': 'application/gzip'}
        blob.upload_from_string(gzipped_data)
        logging.info(f"Bigquery Data DataFrame: Uploaded to GCS")
        print("Uploaded")
        logging.info(f"Bigquery Data Dump to Dev GCS Buckets: Completed")
    except Exception as e:
        print(f'Bigquery Data Dump to Dev GCS Buckets: FAILED {e}')
        logging.critical(f"Bigquery Data Dump to Dev GCS Buckets: FAILED {e}")
        sys.exit()
    # Return the results
    return

def create_table(conn):
    try: 
        #Establishing the connection
        logging.info("Creating table in Cloud SQL...")
        #Creating a cursor object using the cursor() method

        cursor = conn.cursor()

        # #Doping infrare_prices_temp table if already exists.
        cursor.execute(f"DROP TABLE IF EXISTS {temp_table}")


        #Creating table as per requirement
        sql =f'''CREATE TABLE {temp_table}(
        id bigint,
        observation_date date,
        observation_time time,
        pos varchar,
        origin varchar,
        destination varchar,
        is_one_way int,
        outbound_travel_stop_over varchar,
        outbound_stop_over_count int,
        inbound_travel_stop_over varchar,
        inbound_stop_over_count int,
        carrier varchar,
        outbound_flight_no varchar,
        inbound_flight_no varchar,
        outbound_departure_date date,
        outbound_departure_time time,
        outbound_arrival_date date,
        outbound_arrival_time time,
        inbound_departure_date date,
        inbound_departure_time time,
        inbound_arrival_date date,
        inbound_arrival_time time,
        outbound_fare_basis varchar,
        inbound_fare_basis varchar,
        outbound_booking_class varchar,
        inbound_booking_class varchar,
        price_exc float,
        price_inc float,
        tax float,
        currency varchar,
        source varchar,
        price_outbound float,
        price_inbound float,
        is_tax_inc_outin int,
        search_class varchar,
        outbound_fare_family varchar,
        inbound_fare_family varchar,
        outbound_seats varchar,
        inbound_seats varchar,
        min_stay int,
        outbound_flight_duration int,
        inbound_flight_duration int,
        outbound_DTD int,
		inbound_DTD int,
		outbound_DOW int,
		inbound_DOW int,
		price_min float,
		price_avg float,
		price_max float
        )'''
        cursor.execute(sql)
        
        print("Table created Successfully........")
        logging.info("Table created Successfully in Cloud SQL........")
        
        conn.commit()

    except Exception as e:
        print(e) 
        logging.critical("FAILED to create table in Cloud SQL........\n ERROR:" + str(e))
        conn.close()
        sys.exit()

def copyfunction(conn,curr_date):
    try:
        file_list=os.listdir(f"{bucket_mount_dir}/{curr_date}")
        # print(file_list)

        #Creating a cursor object using the cursor() method
        cursor = conn.cursor()

        this_copy= f'''COPY {main_table} FROM STDIN with CSV DELIMITER as '|' '''
        file_inserted = 0
        if file_list:
            logging.info("Started file copying")
            for filename in file_list:
                gz_file = f"{bucket_mount_dir}/{curr_date}/"+filename
                if os.path.getsize(gz_file) > 20:
                    with gzip.open(gz_file,  'rb') as this_file:
                        cursor.copy_expert(this_copy, this_file)
                        file_inserted += 1
                        logging.info(f"file name - {this_file}")
                        conn.commit()
                else:
                    # skip the empty file
                    continue
            else:
                # if inserted file is more than 0 then commit and continue else exit
                if file_inserted > 0:
                    # conn.commit()
                    pass
                else:
                    logging.critical("Either file wasn't present or of 0 size.")
                    conn.close()
                    sys.exit() 
        
        else:
            print("No data present for this date")
            logging.critical("No data present for this date")
            conn.close()
            sys.exit()
        
    
    except FileNotFoundError as e:
        print('File does not exist')
        logging.critical(f"Data bucket for date {curr_date} does not exist")
        conn.close()
        sys.exit()

def delete_query(conn):
    try:
      logging.info("DELETE Query Started........")
      with conn.cursor() as cursor:
        logging.info("Running 1nd DELETE Query..")
        cursor.execute(f"""
            DELETE FROM {main_table}
            WHERE observation_date <= (DATE'{prev_date}' - interval '14 days')
            AND airline_key IN (
                SELECT airline_key
                FROM {main_table}
                WHERE observation_date >= (DATE'{prev_date}' - interval '13 days')
            )
        """)

        print ("Running 2rd DELETE Query")
        logging.info("Running 2nd DELETE Query..")
        cursor.execute(f"""
            DELETE from {main_table} 
            WHERE outbound_departure_date <= '{prev_date}'
        """)

        conn.commit()
        logging.info("DELETE Query Completed........")

        date_obj = datetime.strptime(str(prev_date), "%Y-%m-%d")
        is_sunday = date_obj.weekday() == 6
        if is_sunday:

            print ("Running VACUUM")
            logging.info("Running VACUUM")
            old_isolation_level = conn.isolation_level
            conn.set_isolation_level(0)
            query = "VACUUM FULL"
            cursor.execute(query)
            conn.set_isolation_level(old_isolation_level)

            conn.commit()

    except Exception as e:
        logging.critical(f"DELETE Query Failed: {e}")
        conn.close()
        sys.exit()

def data_transfer(conn):
    #Establishing the connection
    try:
        logging.info("Starting data transfer job in Cloud SQl from Temporary Table to Main table")
        #Creating a cursor object using the cursor() method
        cursor = conn.cursor()

        sql = f"DELETE FROM {main_table} where outbound_departure_date >= '{prev_date}'"
        cursor.execute(sql)
        print("data from main table deleted Successfully........")
        logging.info("Deleted previous date data from main table Successfully........")


        # sql1 = f'''INSERT INTO {main_table} SELECT * FROM {temp_table}'''
        # cursor.execute(sql1)
        # print("Data Successfully copied from temp table to main table")
        # logging.info("Added Current day data to Main table Successfully........")


        # sql2 = f'''DROP TABLE {temp_table}'''
        # cursor.execute(sql2)
        # print("Temp table droped")
        # logging.info("Temporary table deleted Successfully........")

        conn.commit()

    except Exception as e:
        print(e)
        logging.critical("FAILED data transfer job in Cloud SQl from Temporary Table to Main table...... \n ERROR : " + str(e))
        conn.close()
        sys.exit()

def pre_table_operations(conn):
    try:
        logging.info("Starting Pre operations")
        cursor = conn.cursor()

        cursor.execute(f"ALTER TABLE {main_table} SET UNLOGGED") 
        logging.info(f"Unlogged {main_table}")

        cursor.execute(f"ALTER TABLE {main_table} DROP CONSTRAINT IF EXISTS infare_prices_pkey") 
        logging.info("Dropped constraint index infare_prices_pkey")

        cursor.execute("DROP index infare_price_currency_idx")
        logging.info("Dropped index infare_price_currency_idx")

        cursor.execute("DROP index infare_price_carrier_idx")
        logging.info("Dropped index infare_price_carrier_idx")

        cursor.execute("DROP index price_idx")
        logging.info("Dropped index price_idx")

    except Exception as e:
        print(e)
        logging.critical("FAILED drop indexes \n ERROR : " + str(e))
        conn.close()
        sys.exit()

def post_table_operations(conn):
    try:
        logging.info("Starting Post operations")
        cursor = conn.cursor()

        cursor.execute(f"ALTER TABLE {main_table} SET LOGGED") 
        conn.commit()
        logging.info(f"Logged {main_table}")

        cursor.execute(f'ALTER TABLE {main_table} ADD CONSTRAINT infare_prices_pkey PRIMARY KEY ("id")') 
        conn.commit()
        logging.info("Created constraint index infare_prices_pkey")

        cursor.execute("Create index infare_price_currency_idx on infare_prices(currency)")
        conn.commit()
        logging.info("Created index infare_price_currency_idx")

        cursor.execute("Create index infare_price_carrier_idx on infare_prices(carrier)")
        conn.commit()
        logging.info("Created index infare_price_carrier_idx")

        cursor.execute("Create index price_idx on infare_prices(origin, destination, outbound_departure_date, is_one_way, search_class)")
        conn.commit()
        logging.info("Created index price_idx")


    except Exception as e:
        print(e)
        logging.critical("FAILED create indexes \n ERROR : " + str(e))
        conn.close()
        sys.exit()

def check_postgres_data(conn):
    
    print("Checking for all missing observaiton_dates from postgres table")
    logging.info("Checking for all missing observaiton_dates from postgres table")

    with conn.cursor() as cursor:

        cursor.execute(f" SELECT DISTINCT observation_date FROM infare_prices WHERE observation_date>= DATE'{prev_date}' - interval '13 days' ")
        
        dates_available = cursor.fetchall()

    dates_available = [i[0].strftime("%Y-%m-%d") for i  in dates_available]

    return dates_available


def main():
    with dbConnect() as conn:
        # create_bq_csv()
        logging.info(f"Starting data insertion job for date {prev_date}")
        # create_table(conn)
        # data_transfer(conn)
        # pre_table_operations(conn)
        obs_dates_available = check_postgres_data(conn)
        date_list = [(datetime.strptime(prev_date,"%Y-%m-%d")- timedelta(days=i)).strftime("%Y-%m-%d") for i in range(0,14)]
        dates_to_add = list(set(date_list) - set(obs_dates_available))
        dates_to_add.sort()
        logging.info(f"observation dates {dates_to_add}")
        if len(dates_to_add):
            for obs_date in dates_to_add:
                run_bigquery_query(obs_date)
                copyfunction(conn, obs_date)
        delete_query(conn)
        # post_table_operations(conn)
        # list_blobs()
        #data_import(file_name)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('prev_date', default=date.today())
    args = parser.parse_args()
    prev_date = args.prev_date.strip()
    main()