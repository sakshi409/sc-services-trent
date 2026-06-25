#!/bin/bash
sudo su
INSTANCE=sc-twai-pg-ops
ZONE="us-central1-a"
JOB_NAME="sc-twai-pg-ops"
BUCKET_NAME="sc-qa-twaipoller"
BUCKET_DIR="FaresData"
MAX_WORKERS="6"
PROJECT_ID=`gcloud config get project`
/usr/bin/gcsfuse --implicit-dirs $BUCKET_NAME /root/job/gcs_bucket
docker run --pull=always -e BUCKET_DIR=$BUCKET_DIR -e BUCKET_NAME=$BUCKET_NAME -e  PROJECT_ID=$PROJECT_ID  -e  DATASET_ID=$DATASET_ID  \
     -e  TABLE_ID=$TABLE_ID -e MAX_WORKERS=$MAX_WORKERS -v /root/job/gcs_bucket:/app/gcs_bucket  gcr.io/$PROJECT_ID/$JOB_NAME:latest
/usr/bin/gcloud compute instances stop $INSTANCE --zone $ZONE