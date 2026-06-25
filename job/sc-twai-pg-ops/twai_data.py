import os, re
import json
import hashlib
import logging
from datetime import datetime, timedelta, date
import psycopg2
from psycopg2.extras import execute_values
from concurrent.futures import ThreadPoolExecutor, as_completed

logging.basicConfig(level=logging.INFO)

BUCKET_DIR = os.getenv("BUCKET_DIR", None)
username = os.getenv("USERNAME", None) 
password = os.getenv("PASSWORD", None)
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "4"))
DATA_RETENTION_DAYS = int(os.getenv("DATA_RETENTION_DAYS", "6"))

bucket_mount_dir = f"/app/gcs_bucket/{BUCKET_DIR}"
# bucket_mount_dir = f"C:/Users/saikrishna/Desktop/Seatcash/sc-services/2025-08-20"

environment = os.getenv("ENVIRONMENT", "staging")
if environment == "staging":
    from environments.staging import DATABASE, HOST, PORT
elif environment == "production":
    from environments.production import DATABASE, HOST, PORT
else:
    from environments.develop import DATABASE, HOST, PORT

class dbConnect(object):
    def __enter__(self):
        self.conn = psycopg2.connect(
            database=DATABASE,
            user=username,
            password=password,
            host=HOST,
            port=PORT
        )
        return self.conn

    def __exit__(self, exc_class, exc, traceback):
        self.conn.close()

def cleanup_old_data():
    """
    Delete records older than DATA_RETENTION_DAYS while respecting FK constraints.
    - Delete responses older than cutoff
    - Delete requests only if they are older than cutoff AND have no child responses
    """
    try:
        cutoff_date = date.today() - timedelta(days=DATA_RETENTION_DAYS)
        logging.info(f"Cleaning up data older than {cutoff_date} (retention: {DATA_RETENTION_DAYS} days)")

        with dbConnect() as conn:
            with conn.cursor() as cur:
                # 1. Delete old responses
                response_sql = """
                    DELETE FROM sc_twai_response
                    WHERE created_at < %s;
                """
                cur.execute(response_sql, (cutoff_date,))
                deleted_responses = cur.rowcount

                # 2. Delete old requests that have no remaining responses
                request_sql = """
                    DELETE FROM sc_twai_search_request r
                    WHERE created_at < %s
                      AND NOT EXISTS (
                          SELECT 1 FROM sc_twai_response resp
                          WHERE resp.search_id = r.id
                      );
                """
                cur.execute(request_sql, (cutoff_date,))
                deleted_requests = cur.rowcount

                conn.commit()

        logging.info(f"Deleted {deleted_requests} old requests and {deleted_responses} old responses")

    except Exception as e:
        logging.error(f"Error during cleanup: {e}")

def process_market(base_path, market):
    """
    Process a single market folder using batched inserts.
    Returns summary dict for reporting.
    """
    market_path = os.path.join(base_path, market)
    logging.info(f"Started Market insertion: {market}")

    request_prefix = os.path.join(market_path, "Request")
    response_prefix = os.path.join(market_path, "Response")

    if not os.path.exists(request_prefix):
        logging.warning(f"Missing request folder for {market}")
        return
    
    if not os.path.exists(response_prefix):
        logging.warning(f"Missing response folder for {market}")
        return

    request_rows = []
    response_files = []

    # Collect requests
    for file in os.listdir(request_prefix):
        req_path = os.path.join(request_prefix, file)
        res_path = os.path.join(response_prefix, file)

        if not os.path.exists(req_path):
                logging.warning(f"Missing request file {file} for {market}")
                continue
        if not os.path.exists(res_path):
                logging.warning(f"Missing Response file {file} for {market}")
                continue

        try:
            with open(req_path, "r") as f:
                raw_request_data = json.load(f)
        except Exception as e:
            logging.error(f"[{market}] Failed to parse request {file}: {e}")
            continue

        request_json_str = json.dumps(raw_request_data, sort_keys=True, default=str)
        request_hash = hashlib.sha256(request_json_str.encode("utf-8")).hexdigest()

        request_rows.append((json.dumps(raw_request_data, default=str), request_hash, datetime.now()))
        response_files.append(res_path)

    if not request_rows:
        logging.info(f"[{market}] No valid request/response pairs found")
        return {"market": market, "requests": 0, "responses": 0, "status": "failed"}

    try:
        with dbConnect() as conn:
            with conn.cursor() as cur:
                # Bulk insert requests
                request_sql = """
                    INSERT INTO sc_twai_search_request (raw_request, request_hash, created_at)
                    VALUES %s
                    RETURNING id;
                """
                execute_values(cur, request_sql, request_rows)
                ids = [row[0] for row in cur.fetchall()]

                # Collect responses with matching search_id
                response_rows = []
                for i, res_path in enumerate(response_files):
                    try:
                        with open(res_path, "r") as f:
                            raw_response_data = json.load(f)
                    except Exception as e:
                        logging.error(f"[{market}] Failed to parse response {os.path.basename(res_path)}: {e}")
                        raw_response_data = {}

                    response_rows.append((json.dumps(raw_response_data, default=str), datetime.utcnow(), ids[i]))

                # Bulk insert responses
                response_sql = """
                    INSERT INTO sc_twai_response (response_data, created_at, search_id)
                    VALUES %s;
                """
                execute_values(cur, response_sql, response_rows)

                conn.commit()

        logging.info(f"[{market}] Inserted {len(request_rows)} requests and {len(response_rows)} responses")
        return {"market": market, "requests": len(request_rows), "responses": len(response_rows), "status": "success"}

    except Exception as e:
        logging.error(f"[{market}] Database error: {str(e)}")
        return {"market": market, "requests": 0, "responses": 0, "status": "failed"}


def process_gcs_data():
    """
    Traverse GCS bucket and insert request/response data into Postgres.
    Threaded per market, batched inserts inside each market.
    At the end prints summary report.
    """
    try:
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

        markets = [
            m for m in os.listdir(base_path)
            if os.path.isdir(os.path.join(base_path, m))
        ]

        results = []
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = [executor.submit(process_market, base_path, market) for market in markets]
            for future in as_completed(futures):
                try:
                    results.append(future.result())
                except Exception as e:
                    logging.error(f"Thread failed: {e}")

        # Aggregate results
        total_requests = sum(r["requests"] for r in results if r)
        total_responses = sum(r["responses"] for r in results if r)
        failed_markets = [r["market"] for r in results if r and r["status"] == "failed"]

        logging.info(f"Final Report for date {formatted_date}")
        logging.info(f"Total markets processed: {len(results)}")
        logging.info(f"Total inserted to sc_twai_search_request: {total_requests}")
        logging.info(f"Total inserted to sc_twai_response: {total_responses}")
        if failed_markets:
            logging.warning(f"Markets failed: {failed_markets}")

    except Exception as e:
        logging.error(f"Error in GCS → Postgres pipeline: {str(e)}")

if __name__ == "__main__":
    process_gcs_data()
    cleanup_old_data()
