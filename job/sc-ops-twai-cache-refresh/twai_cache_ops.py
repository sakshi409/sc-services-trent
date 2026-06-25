from google.cloud import storage, bigquery
import logging
import google.cloud.logging
import os, re, json, hashlib
import pandas as pd
from datetime import date, datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from model import ScTwaiSearchRequest, ScTwaiResponse
import psycopg2 
import psycopg2.extras
import time

# Environment variables
BUCKET_DIR = os.getenv("BUCKET_DIR", None)
BUCKET_NAME = os.getenv("BUCKET_NAME", None)
MAX_SEGMENTS = int(os.getenv("MAX_SEGMENTS", "5"))
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "4"))
DATABASE=os.getenv("DATABASE", None)
HOST=os.getenv("HOST", None)
PORT=os.getenv("PORT", None)
username = os.getenv("USERNAME", None) 
password = os.getenv("PASSWORD", None)
SC_TWAI_SEARCH_REQUEST_TABLE=os.getenv("SC_TWAI_SEARCH_REQUEST_TABLE", None)
SC_TWAI_RESPONSE_TABLE=os.getenv("SC_TWAI_RESPONSE_TABLE", None)

storage_client = storage.Client()
# bucket_mount_dir = f"/app/gcs_bucket/{BUCKET_DIR}"
bucket_mount_dir = f"/app/gcs_bucket/{BUCKET_DIR}"

class dbConnect(object):
    def __init__(self):
        self.host = HOST
        self.port = PORT
        self.user = username
        self.password = password
        self.database = DATABASE

    def __enter__(self):
        self.conn = psycopg2.connect(database=DATABASE, user=username, password=password, host=HOST, port= PORT)
        return self.conn

    def __exit__(self, exc_class, exc, traceback):
        if exc:
            logging.error(f"Database operation failed: {exc}")
            self.conn.rollback()
        else:
            pass
        self.conn.close()

def process_market(market, base_path, failed_markets):
    """
    Worker function.
    Processes all files for one market and performs a blind batch insert.
    Returns (market_name, inserted_count) on success, or (None, 0) on failure.
    """
    market_path = os.path.join(base_path, market)
    if not os.path.isdir(market_path):
        logging.info(f"Skipping non-directory market path: {market_path}")
        return (None, 0)
    
    logging.info(f"Processing market: {market}")
    request_dir = os.path.join(market_path, "Request")
    if not os.path.exists(request_dir):
        logging.warning(f"Missing request folder for {market}")
        return (None, 0)
    
    response_dir = os.path.join(market_path, "Response")
    if not os.path.exists(response_dir):
        logging.warning(f"Missing response folder for {market}")
        return (None, 0)

    request_object_list = []
    response_data_list = []
    
    # process_time = datetime.utcnow() - timedelta(days=2)
    process_time = datetime.utcnow()

    for req_file in os.listdir(request_dir):
        req_path = os.path.join(request_dir, req_file)
        res_path = os.path.join(response_dir, req_file)
        
        if not os.path.exists(res_path):
            logging.warning(f"No response for {req_file} in market {market}")
            continue

        try:
            with open(req_path, "r") as f:
                request_data = json.load(f)
        except json.JSONDecodeError as e:
            logging.error(f"Failed to parse Request file with {req_file}: {e}")
            continue

        try:
            with open(res_path, "r") as f:
                response_data = json.load(f)
        except json.JSONDecodeError as e:
            logging.error(f"Failed to parse Response file with {req_file}: {e}")
            continue

        original_od_ary = request_data.get("OriginDestinationAry", [])
        normalized_od_ary = []
        for segment in original_od_ary:
            new_segment = segment.copy()
            timestamp = new_segment.get("FlightTimestamp", "")
            if timestamp and timestamp.endswith("T00:00"):
                new_segment["FlightTimestamp"] = timestamp + ":00"
            normalized_od_ary.append(new_segment)
            
        normalized_request = {
            "Authentication": {"APIKey": request_data.get("Authentication", {}).get("APIKey", "")},
            "OriginDestinationAry": normalized_od_ary, 
            "Traveller": {"NumberOfAdults": request_data.get("Traveller", {}).get("NumberOfAdults", 1)},
            "Options": {
                "cabin": request_data.get("Options", {}).get("cabin", "Y"), 
                "AirlineList": request_data.get("Options", {}).get("AirlineList", ""),
                "NonStop":request_data.get("Options", {}).get("NonStop", False),
                "ResultCount": int(request_data.get("Options", {}).get("ResultCount", 2000))
            }
        }

        raw_request_str = json.dumps(normalized_request, sort_keys=True, default=str)
        request_hash = hashlib.sha256(raw_request_str.encode('utf-8')).hexdigest()

        request_obj = ScTwaiSearchRequest(
            raw_request=raw_request_str,
            request_hash=request_hash,
            created_at=process_time
        )
        
        if "Errors" not in response_data: response_data["Errors"] = []
        if "ItineraryAry" not in response_data: response_data["ItineraryAry"] = []

        response_dict = {
            "response_data": response_data, 
            "created_at": process_time
            # search_id will be added later
        }
        
        request_object_list.append(request_obj)
        response_data_list.append(response_dict)

    if not request_object_list:
        logging.info(f"No valid data found for market {market}")
        return (None, 0)

    inserted_req_count = 0
    inserted_resp_count = 0
    try:
        with dbConnect() as conn:
            with conn.cursor() as cursor:
                logging.info(f"Starting batch insert for market {market} ({len(request_object_list)} items)...")

                request_data_tuples = [
                    (obj.raw_request, obj.request_hash, obj.created_at)
                    for obj in request_object_list
                ]
                
                insert_req_sql = f"""
                    INSERT INTO {SC_TWAI_SEARCH_REQUEST_TABLE} (raw_request, request_hash, created_at)
                    VALUES %s
                    RETURNING id, request_hash
                """
                
                psycopg2.extras.execute_values(
                    cursor, insert_req_sql, request_data_tuples, page_size=len(request_object_list)
                )
                
                inserted_req_count = cursor.rowcount
                
                returned_ids_hashes = cursor.fetchall()
                hash_to_id_map = {
                    hash_val: id_val for id_val, hash_val in returned_ids_hashes
                }

                responses_to_insert_tuples = []
                for req_obj, resp_dict in zip(request_object_list, response_data_list):
                    search_id = hash_to_id_map.get(req_obj.request_hash)
                    
                    if search_id:
                        responses_to_insert_tuples.append((
                            search_id,
                            json.dumps(resp_dict['response_data']),
                            resp_dict['created_at']
                        ))
                    else:
                        logging.warning(f"Could not find matching search_id for hash {req_obj.request_hash} in market {market}")
                
                if responses_to_insert_tuples:
                    insert_resp_sql = f"""
                        INSERT INTO {SC_TWAI_RESPONSE_TABLE} (search_id, response_data, created_at)
                        VALUES %s
                    """
                    psycopg2.extras.execute_values(
                        cursor, insert_resp_sql, responses_to_insert_tuples, page_size=len(request_object_list)
                    )
                    inserted_resp_count = cursor.rowcount

                conn.commit()
                logging.info(f"Market {market} complete. Inserted {inserted_req_count} requests and {inserted_resp_count} new responses.")

    except Exception as e:
        logging.error(f"Database batch insert failed for market {market}: {e}")
        failed_markets.append(market)
        return (None, 0)

    return (market, inserted_req_count)

def perform_batch_delete(processed_markets, formatted_date):
    """
    Deletes old records from the database ONLY for the markets
    that were just processed, using raw SQL.
    """
    if not processed_markets:
        logging.warning("No markets were successfully processed. Skipping batch delete.")
        return

    logging.info(f"Starting batch delete of data older than {formatted_date} for {len(processed_markets)} markets...")

    try:
        with dbConnect() as conn:
            with conn.cursor() as cursor:
                current_date_obj = datetime.strptime(formatted_date, "%Y-%m-%d").date()
                
                market_conditions_sql = []
                for market in processed_markets:
                    try:
                        origin, dest = market.split('_')
                        
                        origin_sql = f"raw_request LIKE '%%\"DepartureCityCode\": \"{origin}\"%%'"
                        dest_sql = f"raw_request LIKE '%%\"ArrivalCityCode\": \"{dest}\"%%'"

                        market_sql_filter = f"({origin_sql} AND {dest_sql})"
                        market_conditions_sql.append(market_sql_filter)
                    except ValueError:
                        logging.warning(f"Market folder '{market}' is not in expected 'ORIGIN_DEST' format. Skipping from delete.")
                
                if not market_conditions_sql:
                    logging.error("No valid market conditions to build delete query. Aborting delete.")
                    return

                combined_market_sql = " OR ".join(market_conditions_sql)

                old_requests_filter_sql = f"({combined_market_sql}) AND created_at < %s"

                old_request_ids_query_sql = f"SELECT id FROM {SC_TWAI_SEARCH_REQUEST_TABLE} WHERE {old_requests_filter_sql}"
                
                delete_response_sql = f"DELETE FROM {SC_TWAI_RESPONSE_TABLE} WHERE search_id IN ({old_request_ids_query_sql})"
                cursor.execute(delete_response_sql, (current_date_obj,))
                del_res_count = cursor.rowcount

                delete_request_sql = f"DELETE FROM {SC_TWAI_SEARCH_REQUEST_TABLE} WHERE {old_requests_filter_sql}"
                cursor.execute(delete_request_sql, (current_date_obj,))
                del_req_count = cursor.rowcount

                conn.commit()
                logging.info(f"Batch delete complete. Removed {del_req_count} old requests and {del_res_count} old responses.")
    
    except Exception as e:
        logging.error(f"Batch delete failed: {e}")

def retry_failed_markets(failed_markets, base_path, workers=2):
    """
    Retry only the markets in `failed_markets` using a small thread pool (default 2 workers).
    Returns (retry_successes, retry_failures, retry_rows)
    - retry_successes: list of markets recovered on retry
    - retry_failures: list of markets still failed after retry
    - retry_rows: total rows inserted during retry success runs
    """
    if not failed_markets:
        return [], [], 0

    logging.info(f"Retrying {len(failed_markets)} failed markets with {workers} workers...")
    retry_successes = []
    retry_failures = []
    retry_rows = 0

    local_failed_for_retry = []

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [
            executor.submit(process_market, market, base_path, local_failed_for_retry)
            for market in failed_markets
        ]

        for future in as_completed(futures):
            try:
                market_name, row_count = future.result()
                if market_name:
                    retry_successes.append(market_name)
                    retry_rows += (row_count or 0)
                    logging.info(f"Retry success for market {market_name}, inserted {row_count}")
                else:
                    logging.warning("A retry task returned failure (market_name is None).")
            except Exception as e:
                logging.error(f"Exception during retry of a market: {e}")

    retry_failures = list(dict.fromkeys(local_failed_for_retry))  # preserve order, remove dups
    if not retry_failures:
        retry_failures = [m for m in failed_markets if m not in retry_successes]

    logging.info(f"Retry pass finished. Recovered: {len(retry_successes)} | Still failed: {len(retry_failures)} | Rows inserted on retry: {retry_rows}")
    return retry_successes, retry_failures, retry_rows

def copy_gcs_to_postgres():
    try:
        # base_path = r"C:/Users/saikrishna/Desktop/Seatcash/sc-services/FaresData/2025-11-03"
        # formatted_date = os.path.basename(base_path)
        # date_pattern = re.compile(r"\d{4}-\d{2}-\d{2}")
        # if not date_pattern.fullmatch(formatted_date):
        #     logging.error(f"Path does not end in a valid date folder (YYYY-MM-DD): {base_path}")
        #     return
        # if not os.path.exists(base_path):
        #     logging.error(f"Local test data directory not found: {base_path}")
        #     return

        date_pattern = re.compile(r"\d{4}-\d{2}-\d{2}")
        candidates = [
            d for d in os.listdir(bucket_mount_dir)
            if os.path.isdir(os.path.join(bucket_mount_dir, d)) and date_pattern.fullmatch(d)
        ]

        if not candidates:
            logging.warning(f"No date folders found in {bucket_mount_dir}")
            return

        formatted_date = max(candidates)
        base_path = os.path.join(bucket_mount_dir, formatted_date)

        if not os.path.exists(base_path):
            logging.warning(f"No data directory for date {formatted_date}")
            return

        logging.info(f"Processing all markets for date: {formatted_date}")
        markets = [m for m in os.listdir(base_path) if os.path.isdir(os.path.join(base_path, m))]

        total_rows = 0
        processed_markets = []
        failed_markets = []

        # create a mapping from future -> market so we can record which market failed
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = [executor.submit(process_market, market, base_path, failed_markets)
                       for market in markets]

            for future in as_completed(futures):
                try:
                    market_name, row_count = future.result()
                    total_rows += (row_count or 0)
                    if market_name:
                        processed_markets.append(market_name)
                except Exception as e:
                    # process_market is expected to catch DB exceptions and append to failed_markets,
                    # but defensively log here if something bubbled up.
                    logging.error(f"Threaded market processing failed with exception: {e}")

        logging.info(f"Main run complete. Total rows processed: {total_rows}")
        logging.info(f"Successfully processed markets: {processed_markets}")
        logging.info(f"Markets marked failed during main run: {failed_markets}")

        # If there are failed markets, retry them with 2 workers BEFORE performing any deletes
        if failed_markets:
            retry_successes, retry_failures, retry_rows = retry_failed_markets(failed_markets, base_path, workers=2)
            total_rows += retry_rows

            processed_markets.extend(retry_successes)

            if retry_failures:
                logging.error(f"Skipping batch delete because these markets still failed after retry: {retry_failures}")
                return
            else:
                logging.info("All previously failed markets recovered in retry pass. Proceeding to batch delete.")

        perform_batch_delete(processed_markets, formatted_date)
    except Exception as e:
        logging.error(f"Error in copy_gcs_to_postgres: {str(e)}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO) # Simple logging for script
    logging.info("Starting TWAI Data loading from GCS Bucket → Postgres table process")
    copy_gcs_to_postgres()
    logging.info("Completed TWAI Data loading from GCS Bucket → Postgres table process")
