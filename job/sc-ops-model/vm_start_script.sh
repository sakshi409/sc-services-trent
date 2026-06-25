#!/bin/bash

echo "VM started at $(date +"%Y-%m-%d_%H:%M:%S %s ")"

echo "Adding env variables" 
set -a
source /root/job/.env
set +a

/usr/bin/gcsfuse --implicit-dirs $BUCKET_NAME /root/job/gcs_bucket/

echo "Install requirements" 
/usr/bin/pip install -r /root/job/requirements.txt

echo "Running script" 
/usr/bin/python3 /root/job/model_files_ingestion.py $1

echo "VM stopped at $(date +"%Y-%m-%d_%H:%M:%S %s ")"
