import json
from google.cloud import storage, bigquery
import logging
import google.cloud.logging
import os
import pandas as pd
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
# Setup logging
client = google.cloud.logging.Client()
client.setup_logging()
client.logger("ingest_twai_data")

# Environment variables
BUCKET_DIR = os.getenv("BUCKET_DIR", None)
PROJECT_ID = os.getenv("PROJECT_ID", None)
DATASET_ID = os.getenv("DATASET_ID", None)
TABLE_ID = os.getenv("TABLE_ID", None)
MAX_SEGMENTS = int(os.getenv("MAX_SEGMENTS", "5"))
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "4"))
BUCKET_NAME = os.getenv("BUCKET_NAME", None)
PRE_PROCESSED_DATA = "pre_processed_data"

# Paths
storage_client = storage.Client()
bucket_mount_dir = f"/app/gcs_bucket/{BUCKET_DIR}"
# bucket_mount_dir = "C:/Users/saikrishna/Downloads/twai_data_bucket/fares_data"
schema_df = pd.read_csv("/app/twai_data_table_schema.csv")

# Schema to pandas type mapping
type_mapping = {
    "INTEGER": "Int64",
    "FLOAT": "float64",
    "STRING": "str",
    "BOOLEAN": "boolean",
    "TIMESTAMP": "datetime64[ns]",
    "DATE": "date"
}

def to_bool(val):
    if val is None:
        return None
    return bool(val)

def apply_column_types(df, schema_df, type_mapping):
    for _, row in schema_df.iterrows():
        col, dtype = row["name"], row["type"]
        if col not in df.columns:
            continue

        try:
            mapped_type = type_mapping.get(dtype, "str")

            if mapped_type == "date":
                df[col] = pd.to_datetime(df[col], errors="coerce").dt.date

            elif mapped_type == "datetime64[ns]":
                df[col] = pd.to_datetime(
                    df[col],
                    format="mixed",
                    errors="coerce"
                )

            elif mapped_type == "str":
                df[col] = df[col].astype(str)

            else:
                df[col] = df[col].astype(mapped_type)

        except Exception as e:
            logging.warning(
                f"Type cast failed for column '{col}' "
                f"(expected {dtype}, mapping {mapped_type}), "
                f"sample value: {df[col].head(1).values} — error: {e}"
            )

    return df


def extract_search_fields(request_data):
    # Support both PascalCase and camelCase
    options = (
        request_data.get("Options")
        or request_data.get("options")
        or {}
    )

    od_ary = (
        request_data.get("OriginDestinationAry")
        or request_data.get("originDestinationAry")
        or []
    )

    parsed_legs = []
    for od in od_ary:
        ts = od.get("FlightTimestamp") or od.get("flightTimestamp")
        try:
            dt = datetime.fromisoformat(ts) if ts else None
        except Exception:
            dt = None
        if dt:
            parsed_legs.append((dt, od))

    parsed_legs.sort(key=lambda x: x[0])

    outbound_od = parsed_legs[0][1] if parsed_legs else {}
    inbound_od = parsed_legs[1][1] if len(parsed_legs) > 1 else {}

    return {
        "search_airlines": options.get("AirlineList") or options.get("airlineList"),
        "search_search_class": options.get("cabin"),
        "search_is_one_way": 1 if len(parsed_legs) == 1 else 0,

        "search_origin": (
            outbound_od.get("DepartureCityCode")
            or outbound_od.get("departureCityCode")
        ),
        "search_destination": (
            outbound_od.get("ArrivalCityCode")
            or outbound_od.get("arrivalCityCode")
        ),
        "search_departure_date": (
            outbound_od.get("FlightTimestamp")
            or outbound_od.get("flightTimestamp")
        ),
        "search_returned_date": (
            inbound_od.get("FlightTimestamp")
            or inbound_od.get("flightTimestamp")
            if inbound_od else None
        ),
    }


def extract_segment_fields(flight, prefix):
    return {
            f"{prefix}_flight_ref": flight.get("FlightRef"),
            f"{prefix}_fare_brand": flight.get("FareBrand"),
            f"{prefix}_fare_brand_name": flight.get("FareBrandName"),
            f"{prefix}_fare_brand_desc": flight.get("FareBrandDesc"),
            f"{prefix}_fare_brand_amenities": flight.get("FareBrandAmenities"),
            f"{prefix}_departure_airport": flight.get("DepartureAirport"),
            f"{prefix}_departure_airport_name": flight.get("DepartureAirportName"),
            f"{prefix}_departure_terminal": flight.get("DepartureTerminal"),
            f"{prefix}_departure_date_time": flight.get("DepartureDateTime"),
            f"{prefix}_arrival_airport": flight.get("ArrivalAirport"),
            f"{prefix}_arrival_airport_name": flight.get("ArrivalAirportName"),
            f"{prefix}_arrival_terminal": flight.get("ArrivalTerminal"),
            f"{prefix}_arrival_date_time": flight.get("ArrivalDateTime"),
            f"{prefix}_technical_stop": flight.get("TechnicalStop"),
            f"{prefix}_estimated_flying_time": flight.get("EstimatedFlyingTime"),
            f"{prefix}_estimated_flying_time_leg": flight.get("EstimatedFlyingTimeLeg"),
            f"{prefix}_marketing_carrier": flight.get("MarketingCarrier"),
            f"{prefix}_marketing_carrier_logo": flight.get("MarketingCarrierLogo"),
            f"{prefix}_operating_carrier": flight.get("OperatingCarrier"),
            f"{prefix}_operating_carrier_desc": flight.get("OperatingCarrierDesc"),
            f"{prefix}_flight_number": flight.get("FlightNumber"),
            f"{prefix}_flight_seats": flight.get("FlightSeats"),
            f"{prefix}_equipment": flight.get("Equipment"),
            f"{prefix}_equipment_name": flight.get("EquipmentName"),
            f"{prefix}_electronic_ticketing": to_bool(flight.get("ElectronicTicketing")),
            f"{prefix}_cabin": flight.get("Cabin"),
            f"{prefix}_fare_basis": flight.get("FareBasis"),
            f"{prefix}_rbd": flight.get("RBD"),
            f"{prefix}_baggage": flight.get("Baggage")
        }



def load_parquet_to_bq(bucket: str, formatted_date: str):
    """Load a single parquet file into BigQuery (append to partitioned table)."""
    try:
        logging.info("Data insertion to the BQ table started...")
        bq_client = bigquery.Client()
        uri = f"gs://{bucket}/{PRE_PROCESSED_DATA}/{formatted_date}/*.parquet"

        # job_config = bigquery.LoadJobConfig(
        #     source_format=bigquery.SourceFormat.PARQUET,
        #     write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        #     time_partitioning=bigquery.TimePartitioning(
        #         type_=bigquery.TimePartitioningType.DAY,
        #         field="observation_date"
        #     )
        # )
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.PARQUET,
            write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        )

        table_id = f"{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}"
        before_count = bq_client.get_table(table_id).num_rows
        load_job = bq_client.load_table_from_uri(uri, table_id, job_config=job_config)
        load_job.result()
        logging.info(f"Loaded data from {uri} into {table_id}")
        after_count = bq_client.get_table(table_id).num_rows
        logging.info(f"Inserted {after_count - before_count} new rows into {table_id}")
    except Exception as e:
        logging.error(f"Error while saving the parquet files to BQ: {e}")
        raise

def process_market(market, base_path, formatted_date):
    market_path = os.path.join(base_path, market)
    if not os.path.isdir(market_path):
        return

    logging.info(f"Processing market: {market}")
    response_dir = os.path.join(market_path, "Response")
    request_dir = os.path.join(market_path, "Request")

    if not os.path.exists(response_dir):
        logging.warning(f"Missing response folder for {market}")
        return 0
    if not os.path.exists(request_dir):
        logging.warning(f"Missing request folder for {market}")
        return 0
    
    response_files = set(os.listdir(response_dir))
    request_files = set(os.listdir(request_dir))

    missing_requests = response_files - request_files
    if missing_requests:
        logging.warning(f"Missing request files: {missing_requests}")

    rows = []
    for res_file in os.listdir(response_dir):
        res_path = os.path.join(response_dir, res_file)
        req_path = os.path.join(request_dir, res_file)

        if not os.path.exists(req_path):
            logging.warning(
                f"Request file not found for response file: {res_file}"
            )
            continue

        with open(res_path, "r") as f:
            try:
                raw_response_data = json.load(f)
            except json.JSONDecodeError as e:
                logging.error(f"Failed to parse {res_file}: {e}")
                continue

        with open(req_path, "r") as f2:
            try:
                request_data = json.load(f2)
            except json.JSONDecodeError as e:
                logging.error(f"Failed to parse {res_file}: {e}")
                continue

        search_fields = extract_search_fields(request_data)

        response_data = raw_response_data.get("ItineraryAry")
        if not response_data:
            continue

        for data in response_data:
            row = {
                "observation_date": formatted_date,
                **search_fields,
                "itinerary_ref": data.get("ItineraryRef"),
                "itinerary_token": data.get("ItineraryToken"),
                "fare_brand": data.get("FareBrand"),
                "fare_brand_name": data.get("FareBrandName"),
                "fare_brand_desc": data.get("FareBrandDesc"),
                "fare_brand_amenities": data.get("FareBrandAmenities"),
                "fare_type": data.get("FareType"),
                "special_text": data.get("SpecialText"),
                "ticket_type": data.get("TicketType"),
                "recommended": data.get("Recommended"),
                "block_logo": data.get("BlockLogo"),
                "validating_carrier": data.get("ValidatingCarrier"),
                "validating_carrier_logo": data.get("ValidatingCarrierLogo"),
                "last_ticketing_date": data.get("LastTicketingDate"),
                "currency": data.get("Currency"),
                "grand_total": data.get("GrandTotal"),
                "grand_tax": data.get("GrandTax"),
                "adult_count": data.get("AdultCount"),
                "adult_total": data.get("AdultTotal"),
                "adult_tax": data.get("AdultTax"),
                "adult_service_fee": data.get("AdultServiceFee"),
                "child_count": data.get("ChildCount"),
                "child_total": data.get("ChildTotal"),
                "child_tax": data.get("ChildTax"),
                "child_service_fee": data.get("ChildServiceFee"),
                "infant_count": data.get("InfantCount"),
                "infant_total": data.get("InfantTotal"),
                "infant_tax": data.get("InfantTax"),
                "infant_service_fee": data.get("InfantServiceFee"),
                "infant_with_seat_count": data.get("InfantWithSeatCount"),
                "infant_with_seat_total": data.get("InfantWithSeatTotal"),
                "infant_with_seat_tax": data.get("InfantWithSeatTax"),
                "infant_with_seat_service_fee": data.get("InfantWithSeatServiceFee"),
                "additional_fare_ary": data.get("AdditionalFareAry"),
            }

            for direction_idx, leg_label in enumerate(["outbound", "inbound"]):
                leg = data["LegAry"][direction_idx] if direction_idx < len(data["LegAry"]) else {}
                flight = leg.get("FlightAry", [])
                row.update({f"{leg_label}_seg_leg_ref": leg.get("LegRef")})

                for seg_index in range(MAX_SEGMENTS):
                    prefix = f"{leg_label}_seg{seg_index + 1}"
                    if seg_index < len(flight):
                        row.update(extract_segment_fields(flight[seg_index], prefix))
                    else:
                        row.update({key: None for key in extract_segment_fields({}, prefix)})

            rows.append(row)

    if not rows:
        return 0
    if rows:
        df = pd.DataFrame(rows)
        apply_column_types(df, schema_df, type_mapping)

        output_base = os.path.join("/app/gcs_bucket", PRE_PROCESSED_DATA, formatted_date)
        os.makedirs(output_base, exist_ok=True)
        output_path = os.path.join(output_base, f"{market}.parquet")

        try:
            df.to_parquet(output_path, index=False)
            # Ensure TIMESTAMP compatibility with BigQuery
            df["search_departure_date"] = df["search_departure_date"].astype("datetime64[us]")
            row_count = len(df)
            logging.info(f"Saved {row_count} rows for market {market} to {output_path}")
            return row_count
        except Exception as e:
            logging.error(f"Failed to save Parquet for market {market}: {e}")
            return 0
    return 0

def copy_gcs_to_parquet():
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

        logging.info(f"Total rows written to Parquet for {formatted_date}: {total_rows}")


        load_parquet_to_bq(BUCKET_NAME, formatted_date)

    except Exception as e:
        logging.error(f"Error converting GCS JSON to Parquet and saving it to the BQ: {str(e)}")


if __name__ == "__main__":
    logging.info("Starting TWAI JSON → Parquet (per-market) process")
    copy_gcs_to_parquet()
    logging.info("Completed TWAI JSON → Parquet (per-market) process")
    

