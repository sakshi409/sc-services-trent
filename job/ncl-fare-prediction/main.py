import os
from datetime import date, datetime, time
import sys
import requests
import json
import logging
import google.cloud.logging
# from google.cloud import storage
from subprocess import Popen, PIPE, STDOUT, run
import pandas as pd
import shutil
import numpy as np
from typing import Optional, List
from pydantic import BaseModel, validator, parse_obj_as
from data_validation_model import CruiseBooking, Preprocessing
from processing import check_resp
from google.cloud import bigquery

environment = os.getenv("ENVIRONMENT", None)
if environment == "staging":
	from environments.staging import (
					FTP_HOST,
					FTP_USER, 
					FTP_PASS, 
					INPUT_BUCKET_NAME,
					BUCKET_NAME,
					METADATA_FILE,
					PROJECT_ID,
					BQ_DATASET_ID,
					SLACK_WEBHOOK,
					VM_LOG_URL,
					API_BASE_URL
					)
elif environment == "production":
	from environments.production import (
		FTP_HOST,
		FTP_USER, 
		FTP_PASS, 
		INPUT_BUCKET_NAME,
		BUCKET_NAME,
		METADATA_FILE,
		PROJECT_ID,
		BQ_DATASET_ID,
		SLACK_WEBHOOK,
		VM_LOG_URL,
		API_BASE_URL
	)
else:
	from environments.develop import (
					FTP_HOST,
					FTP_USER, 
					FTP_PASS, 
					INPUT_BUCKET_NAME,
					BUCKET_NAME,
					METADATA_FILE,
					PROJECT_ID,
					BQ_DATASET_ID,
					SLACK_WEBHOOK,
					VM_LOG_URL,
					API_BASE_URL
					)	

WORKING_DIR = os.getcwd()
FTP_DIR = os.path.join(WORKING_DIR, "FTP_DIR")
GCS_DIR = os.path.join(WORKING_DIR, "GCS_DIR")

class FarePrediction:
	def __init__(self, job_id):
		self.slack_payload = ""
		self.df = pd.read_csv(os.path.join(GCS_DIR, METADATA_FILE))
		self.job_id = job_id
		self.filter = (self.df['id'] == self.job_id)
		self.job = self.df[self.filter]
	
	def __data_ingestion(self):
		job = self.job['job_date'].values[0]
		logging.info(f"1. Data ingestion step started")
		self.slack_payload += f"\n1. Data ingestion step started"
		try:
			shutil.rmtree(os.path.join(GCS_DIR, "raw", job), ignore_errors=True)
			shutil.copytree(os.path.join(FTP_DIR, "input", job), os.path.join(GCS_DIR, "raw", job), dirs_exist_ok=True)
		except Exception as e:
			logging.critical(f"Failed data ingestion step for {job}, {e}")
			self.slack_payload += f"\nFailed at data ingestion step for job {job}"
			return False
		self.df.loc[self.filter, 'status'] = 'ingestion_done'
		return True
	
	def __pre_processing(self) -> pd.DataFrame:
		job = self.job['job_date'].values[0]
		logging.info(f"2. Pre-processing (validation) step started")
		self.slack_payload += f"\n2. Pre-processing step started"

		raw_dir = os.path.join(GCS_DIR, "raw", job)
		preprocessed_dir = os.path.join(GCS_DIR, 'preprocessed', job)
		os.makedirs(preprocessed_dir, exist_ok=True)

		num_rows_dict = {"total":0, "passed": 0, "failed": 0}

		
		for file in os.listdir(raw_dir):
			if file.endswith('.csv'):
				input_file = os.path.join(raw_dir, file)
				df = pd.read_csv(input_file)
				df = Preprocessing(df)
				data = df.to_dict('records')
				validated_rows = []
				counter = {
					"total": 0,
					"passed": 0,
					"failed": 0
				}
				for i, row in enumerate(data):
					counter['total'] += 1
					try:
						validated_row = CruiseBooking(**row)
						validated_rows.append({**validated_row.dict(), 'VALIDATED': True, 'VALIDATION_ERROR': None})
						counter['passed'] += 1
					except (ValueError, TypeError) as e:
						error = str(e).replace("\n", " ")
						validated_rows.append({**row, 'VALIDATED': False, 'VALIDATION_ERROR': error})
						counter['failed'] += 1
				
				df_validated = pd.DataFrame.from_records(validated_rows)
				df_validated = df_validated.loc[:, ~df_validated.columns.str.match('Unnamed')]

				num_rows_dict['total'] += counter['total']
				num_rows_dict['passed'] += counter['passed']
				num_rows_dict['failed'] += counter['failed']

				preprocessed_file_path = os.path.join(preprocessed_dir, file)
				df_validated.to_csv(preprocessed_file_path, index=False)

		self.slack_payload += "\nResult: " + str(num_rows_dict)
		logging.info(f"Result: , {str(num_rows_dict)}" )
		self.df.loc[self.filter, 'status'] = 'pre_processing_done'	
		return True

	def __processing(self):
		job = self.job['job_date'].values[0]

		logging.info(f"3. Processing (scoring) step started")
		self.slack_payload += f"\n3. Processing step started"

		preprocessed_dir = os.path.join(GCS_DIR, "preprocessed", job)
		processed_dir = os.path.join(GCS_DIR, 'scored', job)
		os.makedirs(processed_dir, exist_ok=True)

		num_rows_dict = {"total":0, "passed": 0, "failed": 0}

		for file in os.listdir(preprocessed_dir):
			if file.endswith('.csv'):
				input_file = os.path.join(preprocessed_dir, file)
				df = pd.read_csv(input_file)
				logging.info(f"Scoring file {input_file}")

				scored_df = check_resp(API_BASE_URL,df)
				scored_df.to_csv(os.path.join(processed_dir, file), index=False)

				num_rows_dict['total'] += len(scored_df)
				num_rows_dict['passed'] += (scored_df['PREDICTION_AVAILABLE'] == True).sum()
				num_rows_dict['failed'] += (scored_df['PREDICTION_AVAILABLE'] == False).sum()

		self.slack_payload += "\nResult: " + str(num_rows_dict)
		logging.info(f"Result: , {str(num_rows_dict)}" )
		self.df.loc[self.filter, 'status'] = 'processing_done'
		return True
	
	def __post_processing(self):
		job = self.job['job_date'].values[0]

		logging.info(f"4. Post-processing (dumping) step started")
		self.slack_payload += f"\n3. Post-processing step started"

		processed_dir = os.path.join(GCS_DIR, 'scored', job)
		post_process_dir = os.path.join(GCS_DIR, 'processed', job)
		os.makedirs(post_process_dir, exist_ok=True)

		client = bigquery.Client()

		for file in os.listdir(processed_dir):
			if file.endswith('.csv'):
				input_file = os.path.join(processed_dir, file)
				df = pd.read_csv(input_file)
				df['ID'] = df['ID'].astype(str)
				#df['Note'] = df['Note'].astype(str)
				# df['PREDICTED_FARE'] = df['PREDICTED_FARE'].astype(float)
				#df['CURRENT_LOWEST_FARE'] = df['CURRENT_LOWEST_FARE'].astype(float)
				#df['VALIDATION_ERROR'] = df['VALIDATION_ERROR'].astype(str)
				
				df1 = df.copy()
				
				df = df.drop(columns = ['PREDICTION_AVG','PREDICTION_HIGH', 'TREND_API_STATUS_CODE','TREND_API_RESPONSE', 'PRICE_API_STATUS_CODE', 'PRICE_API_RESPONSE'], axis=1)
				df = df.rename(columns={'BUDGET_PP': 'BUDGET (pp)', 'SAILING_ID': 'SAILING ID'})
				df = df.drop(columns = ['Note', 'USE_CASE'], axis=1)
				
				df.to_csv(os.path.join(post_process_dir, file), index=False)
				output_file = os.path.join(post_process_dir, file)
				
				try:
					os.makedirs(os.path.join(FTP_DIR, "output", job), exist_ok=True)
					shutil.copy2(output_file, os.path.join(FTP_DIR, "output", job))
				except Exception as e:
					logging.critical(f"Failed to dump data to FTP for {job}, {e}")
					self.slack_payload += f"\nFailed to dump data to FTP for {job}"
					return False
				
				df1['JOB_DATE'] = job
				df1['FILE_NAME'] = file
				df1['created_at'] = pd.to_datetime(datetime.now())
				#filt = (df1['VALIDATED'] == True )
				#df1= df1[filt]

				# send data to bigquery from scored subdirectory
				table_id = f"{PROJECT_ID}.{BQ_DATASET_ID}.processed"
				table = bigquery.Table(table_id)

				try:
					job_config = bigquery.LoadJobConfig(
						autodetect=False, source_format=bigquery.SourceFormat.CSV, write_disposition="WRITE_APPEND"
					)
					bq_job = client.load_table_from_dataframe(
						df1, table, job_config=job_config
					)
					bq_job.result()
					logging.info(f"Data loaded to BigQuery table")
					self.slack_payload += f"\nData loaded of {file} to BigQuery table"
				except Exception as e:
					logging.critical(f"Failed to load data to BigQuery: {e}")
					self.slack_payload += f"\nFailed to load data of {file} to BigQuery"
					return False
				
		self.df.loc[self.filter, 'status'] = 'done'

		return True

	def __save_info(self):
		self.df.to_csv(os.path.join(GCS_DIR, METADATA_FILE), index=False)
		
	
	def start(self):
		status = self.job['status'].values[0]
		job_date = self.job['job_date'].values[0]
		logging.info(f"Starting job: {job_date}")
		self.slack_payload += f"\nStarting job: {job_date}"
		if status == "initial":
			func_order = [self.__data_ingestion, self.__pre_processing, self.__processing, self.__post_processing]
		elif status == "ingestion_done":
			func_order = [self.__pre_processing, self.__processing, self.__post_processing]	
		elif status == "pre_processing_done":
			func_order = [self.__processing, self.__post_processing]	
		elif status == "processing_done":
			func_order = [self.__post_processing]	

		for f in func_order:
			result = f()
			if not result:
				# stop execution of function
				break
		else:
			self.__save_info()

		

def mount_directory(command):
	""" Mount Ftp server drive """
	pipe=execute_shell_command(command)
	output,error = pipe.communicate()
	return pipe.returncode

def execute_shell_command(command):
	""" Provides the ability to execute shell command """
	process = Popen(command,
			stdout=PIPE,
			stderr=PIPE,
			shell=True,
			universal_newlines=True)
	return process

def send_slack_alert(payload):
	""" Sends slack alerts """
	vm_logs_uri = VM_LOG_URL
	payload += f"\nFor more information <{vm_logs_uri} | View Logs>"
	slack_payload_msg = {"text" : payload}
	slack_webhook = SLACK_WEBHOOK 
	requests.post(slack_webhook, json.dumps(slack_payload_msg))

def metadata_management(all_jobs):
	""" generarates/read metadata file and send back jobs"""
	if os.path.exists(os.path.join(GCS_DIR, METADATA_FILE)):
		df = pd.read_csv(os.path.join(GCS_DIR, METADATA_FILE))

		# fetching previous jobs that are not done to pending list
		filt = (df['status'] != "done")
		pending_jobs = [] 
		data = []

		# filt2 = (df['job_date'] not in all_jobs)
		start_index = len(df) 
		for job in all_jobs:
			filt = (df['job_date'] == job) 
			if df[filt].empty:
				start_index += 1
				data.append({
					'id': start_index,
					"created_at": str(datetime.now()),
					"updated_at": str(datetime.now()),
					"job_date": job,
					"status": "initial",
					"retry_count": 0,
					"last_retry_date": None 	
				}) 
				pending_jobs.append(start_index)
			elif df[filt]['status'].values[0] != "done":
				id = df[filt]['id'].values[0]
				pending_jobs.append(id)
				df.loc[(df['id'] == id), ["retry_count", "last_retry_date"]] = df[filt]['retry_count'].values[0] + 1, str(datetime.now()) 
		if len(data):
			df2 = pd.DataFrame(data)
			df.reset_index(drop=True, inplace=True)
			df2.reset_index(drop=True, inplace=True)
			df = pd.concat([df, df2], ignore_index=True)
	else:
		data = []
		pending_jobs = []
		for index, job in enumerate(all_jobs, start=1):
			data.append({
				"id": index,
				"created_at": str(datetime.now()),
				"updated_at": str(datetime.now()),
				"job_date": job,
				"status": "initial",
				"retry_count": 0,
				"last_retry_date": None 
			})
			pending_jobs.append(index)
		
		df = pd.DataFrame(data)	

	# update metadata file
	print("pending_jobs", pending_jobs)
	df.to_csv(os.path.join(GCS_DIR, METADATA_FILE), index=False)
	return pending_jobs

if __name__ == "__main__":
	slack_payload = ""
	# cloud logging
	client = google.cloud.logging.Client()
	client.setup_logging()
	client.logger("ncl_etl")

	# mount ftp directory
	# command = f"curlftpfs -o umask=0000 ftp://{FTP_USER}:{FTP_PASS}@{FTP_HOST} {FTP_DIR}"
	# returnedCode = mount_directory(command)
	os.makedirs(FTP_DIR, exist_ok=True)
	command = f"/usr/bin/gcsfuse --implicit-dirs {INPUT_BUCKET_NAME} {FTP_DIR}"
	returnedCode = mount_directory(command)

	if returnedCode != 0:
		logging.critical("Failed to Mount FTP server")
		slack_payload +=  "Failed to Mount FTP server"
		send_slack_alert(slack_payload)
		sys.exit(1)
	else:
		logging.info("FTP server mounted Successfully")
		slack_payload +=  "FTP server mounted Successfully"

	# mount gcs directory
	os.makedirs(GCS_DIR, exist_ok=True)
	command = f"/usr/bin/gcsfuse --implicit-dirs {BUCKET_NAME} {GCS_DIR}"
	returnedCode = mount_directory(command)
	
	if returnedCode != 0:
		logging.critical("Failed to Mount GCS bucket")
		slack_payload +=  "Failed to Mount GCS bucket"
		send_slack_alert(slack_payload)
		sys.exit(1)
	else:
		logging.info("GCS bucket mounted Successfully")
		slack_payload +=  "\nGCS bucket mounted Successfully"

	os.chdir(os.path.join(FTP_DIR, "input"))
	all_jobs =sorted(filter(os.path.isdir, os.listdir(os.path.join(FTP_DIR, "input"))), key=os.path.getmtime)
	
	pending_jobs = metadata_management(all_jobs)

	for job in pending_jobs:
		obj = FarePrediction(job)
		obj.start()
		slack_payload += obj.slack_payload

	# print(slack_payload)
	send_slack_alert(slack_payload)
