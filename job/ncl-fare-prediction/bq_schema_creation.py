from google.cloud import bigquery
import os
environment = os.getenv("ENVIRONMENT", None)
if environment == "staging":
	from environments.staging import (
					PROJECT_ID,
					BQ_DATASET_ID
					)
elif environment == "production":
	from environments.production import (
					PROJECT_ID,
					BQ_DATASET_ID
					)
else:
	from environments.develop import (
					PROJECT_ID,
					BQ_DATASET_ID
					)

def bigquery_schema():
    schema =    [
		bigquery.SchemaField('created_at', 'DATETIME'),
		bigquery.SchemaField('USE_CASE', 'INTEGER'),
		bigquery.SchemaField('Note', 'STRING'),
		bigquery.SchemaField('SAILING_ID', 'STRING'),
		bigquery.SchemaField('ID', 'STRING'),
		bigquery.SchemaField('ORIG', 'STRING'),
		bigquery.SchemaField('DEST', 'STRING'),
		bigquery.SchemaField('ARRIVE_BY_DATE', 'STRING'),
		bigquery.SchemaField('ARRIVE_BY_TIME', 'STRING'),
		bigquery.SchemaField('RET_DATE', 'STRING'),
		bigquery.SchemaField('DEP_AFTER_TIME', 'STRING'),
		bigquery.SchemaField('NUM_PAX', 'STRING'),
		bigquery.SchemaField('CABIN_REQ', 'STRING'),
		bigquery.SchemaField('TICKET_BY', 'STRING'),
		bigquery.SchemaField('CHG_BY', 'STRING'),
		bigquery.SchemaField('CURRENCY', 'STRING'),
		bigquery.SchemaField('BUDGET_PP', 'FLOAT'),  
		bigquery.SchemaField('PREF_CARRIERS', 'STRING'),
		bigquery.SchemaField('OUT_CARRIER', 'STRING'),
		bigquery.SchemaField('OUT_FLT_NUM', 'STRING'),
		bigquery.SchemaField('OUT_FLT_DATE', 'STRING'),
		bigquery.SchemaField('RET_CARRIER', 'STRING'),
		bigquery.SchemaField('RET_FLT_NUM', 'STRING'),
		bigquery.SchemaField('RET_FLT_DATE', 'STRING'),
		bigquery.SchemaField('FARE', 'FLOAT'),
		bigquery.SchemaField('CABIN_BKD', 'STRING'),
		bigquery.SchemaField('DATE_BKD', 'STRING'),
		bigquery.SchemaField('DATE_TKTD', 'STRING'),
		bigquery.SchemaField('FARE_TKTD', 'FLOAT'),
		bigquery.SchemaField('CHG_FEE', 'FLOAT'),
		bigquery.SchemaField('VALIDATED', 'BOOLEAN'),
		bigquery.SchemaField('VALIDATION_ERROR', 'STRING'),
		bigquery.SchemaField('PREDICTED_FARE', 'FLOAT'),
		bigquery.SchemaField('PREDICTION_AVG', 'FLOAT'),
		bigquery.SchemaField('PREDICTION_HIGH', 'FLOAT'),
		bigquery.SchemaField('RECOMMENDED_BKG_DT', 'STRING'),
		bigquery.SchemaField('CURRENT_LOWEST_FARE', 'FLOAT'),
		bigquery.SchemaField('PREDICTION_AVAILABLE', 'BOOLEAN'),
		bigquery.SchemaField('RECOMMENDED_CARRIER', 'STRING'),
		bigquery.SchemaField('CURRENT_FARE_BELOW_BUDGET', 'STRING'),
		bigquery.SchemaField('JOB_DATE', 'DATE'),
		bigquery.SchemaField('FILE_NAME', 'STRING'),
		bigquery.SchemaField('TREND_API_STATUS_CODE', 'INTEGER'),
		bigquery.SchemaField('TREND_API_RESPONSE', 'STRING'),
		bigquery.SchemaField('PRICE_API_STATUS_CODE', 'INTEGER'),
		bigquery.SchemaField('PRICE_API_RESPONSE', 'STRING')
            ]
            
    return schema

def create_bigquery_table(PROJECT_ID, BQ_DATASET_ID):
    client = bigquery.Client(project=PROJECT_ID)
    table_id = f"{PROJECT_ID}.{BQ_DATASET_ID}.processed"
    table = bigquery.Table(table_id, schema=bigquery_schema())
    table.time_partitioning = bigquery.TimePartitioning(field='JOB_DATE')
    table = client.create_table(table, exists_ok=True)
    return table


if __name__ == "__main__":
	try:
		create_bigquery_table(PROJECT_ID, BQ_DATASET_ID)
	except Exception as e:
		print(f"error, {e}")