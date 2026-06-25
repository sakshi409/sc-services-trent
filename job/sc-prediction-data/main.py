import json
from google.cloud import storage, bigquery
import logging
import google.cloud.logging
import os
import pandas as pd
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

# Setup logging
client = google.cloud.logging.Client()
client.setup_logging()
client.logger("ingest_twai_data")

# Environment variables
BUCKET_DIR = os.getenv("BUCKET_DIR", None)
PROJECT_ID = os.getenv("PROJECT_ID", None)
DATASET_ID = os.getenv("DATASET_ID", None)
TABLE_ID = os.getenv("TABLE_ID", None)
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "4"))
BUCKET_NAME = os.getenv("BUCKET_NAME", None)
PREDICTION_NDJSON_DATA = "prediction_ndjson_data"

# Paths

bucket_mount_dir = f"/app/gcs_bucket/{BUCKET_DIR}"



def flatten_response(raw_response, observation_date, search_info):
    """Flatten JSON response (per airline/market) into schema rows."""
    rows = []
    for item in raw_response.get("items", []):
        base = {
            "observation_date": observation_date,
            "search_aggregate": search_info.get("aggregate"),
            "search_airline": search_info.get("airline"),
            "search_departure_date": search_info.get("departureDate"),
            "search_destination": search_info.get("destination"),
            "search_include_summary": bool(search_info.get("includeSummary")) if search_info.get("includeSummary") is not None else None,
            "search_locale": search_info.get("locale"),
            "search_max_stops": search_info.get("maxStops"),
            "search_min_stops": search_info.get("minStops"),
            "search_origin": search_info.get("origin"),
            "search_returned_date": search_info.get("returnedDate"),
            "search_search_class": search_info.get("searchClass"),
            "search_search_id": search_info.get("searchId"),
            "search_search_date": search_info.get("searchDate"),
            "search_model_version": search_info.get("modelVersion"),
            "items_airline": item.get("airline"),
            "items_aggregate": item.get("aggregate"),
            "items_currency": item.get("currency"),
            "items_search_class": item.get("searchClass"),
            "items_updated_at": item.get("updatedAt"),
            "items_data": item.get("data", []),
            "items_summary_booking_date": item.get("summary", [{}])[0].get("bookingDate") if item.get("summary") else None,
            "items_summary_confidence": item.get("summary", [{}])[0].get("confidence") if item.get("summary") else None,
            "items_summary_lowest_trend_price": item.get("summary", [{}])[0].get("lowestTrendPrice") if item.get("summary") else None,
            "items_summary_trend": item.get("summary", [{}])[0].get("trend") if item.get("summary") else None,
            "items_summary_booking_range_min_date": item.get("summary", [{}])[0].get("bookingRange", {}).get("minDate") if item.get("summary") else None,
            "items_summary_booking_range_max_date": item.get("summary", [{}])[0].get("bookingRange", {}).get("maxDate") if item.get("summary") else None,
            "pagination": raw_response.get("pagination")
        }
        rows.append(base)
    return rows


def clean_value(val):
    """Convert NaN/NaT/Infinity into None for BQ compatibility."""
    if isinstance(val, float) and pd.isna(val):
        return None
    return val


def normalize_record(record):
    """Ensure record matches BQ schema types."""
    # Repeated fields: must always be list
    for field in ["search_airline", "search_search_class"]:
        if record.get(field) is None:
            continue
        if not isinstance(record[field], list):
            record[field] = [record[field]]

    # DATE field: items_updated_at must be YYYY-MM-DD
    if record.get("items_updated_at"):
        val = str(record["items_updated_at"])
        if len(val) >= 10:
            record["items_updated_at"] = val[:10]
        else:
            record["items_updated_at"] = None

    return record


def export_to_ndjson(df, output_path):
    """Write DataFrame rows to NDJSON, validating against schema."""
    bad_rows = []
    with open(output_path, "w", encoding="utf-8") as f:
        for idx, row in df.iterrows():
            record = {col: clean_value(val) for col, val in row.items()}
            record = normalize_record(record)

            try:
                line = json.dumps(record, ensure_ascii=False)
                json.loads(line)  # validate JSON
                f.write(line + "\n")
            except Exception as e:
                bad_rows.append((idx, str(e), record))

    if bad_rows:
        logging.warning(f"Skipped {len(bad_rows)} bad rows while exporting {output_path}")
        for row in bad_rows[:3]:
            logging.warning("   ", row)

def load_ndjson_to_bq(bucket: str, formatted_date: str):
    """Load all NDJSON files into BigQuery."""
    try:
        logging.info("Data insertion to the BQ table started...")
        bq_client = bigquery.Client()
        uri = f"gs://{bucket}/{PREDICTION_NDJSON_DATA}/{formatted_date}/*.ndjson"
        table_id = f"{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}"

        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        )

        before_count = bq_client.get_table(table_id).num_rows
        load_job = bq_client.load_table_from_uri(uri, table_id, job_config=job_config)
        load_job.result()
        after_count = bq_client.get_table(table_id).num_rows

        logging.info(f"Loaded data from {uri} into {table_id}")
        logging.info(f"Inserted {after_count - before_count} new rows into {table_id}")
    except Exception as e:
        logging.error(f"Error while saving NDJSON files to BQ: {e}")
        raise

def process_market(market, base_path, formatted_date):
    market_path = os.path.join(base_path, market)
    if not os.path.isdir(market_path):
        return 0

    logging.info(f"Processing market: {market}")
    response_dir = os.path.join(market_path, "Response")
    if not os.path.exists(response_dir):
        logging.warning(f"Missing response folder for {market}")
        return 0

    rows = []
    for res_file in os.listdir(response_dir):
        res_path = os.path.join(response_dir, res_file)
        with open(res_path, "r") as f:
            try:
                raw_response_data = json.load(f)
            except json.JSONDecodeError as e:
                logging.error(f"Failed to parse {res_file}: {e}")
                continue

        raw_response = raw_response_data.get("items")
        if not raw_response:
            continue

        search_info = raw_response_data.get("search", {})
        rows.extend(flatten_response(raw_response_data, formatted_date, search_info))

    if rows:
        df = pd.DataFrame(rows)

        output_base = os.path.join("/app/gcs_bucket", PREDICTION_NDJSON_DATA, formatted_date)
        os.makedirs(output_base, exist_ok=True)
        output_path = os.path.join(output_base, f"{market}.ndjson")

        try:
            export_to_ndjson(df, output_path)
            row_count = len(df)
            logging.info(f"Saved {row_count} rows for market {market} to {output_path}")
            return row_count
        except Exception as e:
            logging.error(f"Failed to save NDJSON for market {market}: {e}")
            return 0
    return 0


def copy_gcs_to_ndjson():
    date_pattern = re.compile(r"\d{4}-\d{2}-\d{2}")
    try:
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
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = [executor.submit(process_market, market, base_path, formatted_date)
                       for market in markets]

            for future in as_completed(futures):
                try:
                    total_rows += future.result()
                except Exception as e:
                    logging.error(f"Threaded market processing failed: {e}")

        logging.info(f"Total rows written to NDJSON for {formatted_date}: {total_rows}")

        load_ndjson_to_bq(BUCKET_NAME, formatted_date)

    except Exception as e:
        logging.error(f"Error converting GCS JSON to NDJSON and saving it to the BQ: {str(e)}")


if __name__ == "__main__":
    logging.info("Starting PREDICTION JSON → NDJSON → BQ process")
    copy_gcs_to_ndjson()
    logging.info("Completed PREDICTION JSON → NDJSON → BQ process")
