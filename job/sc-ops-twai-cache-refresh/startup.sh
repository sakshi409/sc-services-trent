#!/bin/bash
sudo su
INSTANCE=sc-vm-ops
ZONE="us-central1-a"
JOB_NAME="sc-price-ops"
ENVIRONMENT="production"
BUCKET_NAME="sc-prod-twaipoller"
BUCKET_DIR="FaresData"
SC_TWAI_SEARCH_REQUEST_TABLE="sc_twai_search_request"
SC_TWAI_RESPONSE_TABLE="sc_twai_response"
USERNAME="sc-ops-db-user23"
PASSWORD='''CfnCBo}4J]k+Xtq{'''
DATABASE="sc-services"
HOST="10.122.17.3"
PORT="5432"
MAX_SEGMENTS="5"
MAX_WORKERS="2"
PROJECT_ID=`gcloud config get project`
/usr/bin/gcsfuse --implicit-dirs $BUCKET_NAME /root/job/gcs_bucket
docker run --pull=always -e ENVIRONMENT=$ENVIRONMENT -e BUCKET_DIR=$BUCKET_DIR -e  BUCKET_NAME=$BUCKET_NAME  -e  SC_TWAI_SEARCH_REQUEST_TABLE=$SC_TWAI_SEARCH_REQUEST_TABLE -e SC_TWAI_RESPONSE_TABLE=$SC_TWAI_RESPONSE_TABLE \
     -e  USERNAME=$USERNAME  -e  PASSWORD=$PASSWORD -e DATABASE=$DATABASE -e HOST=$HOST -e PORT=$PORT -e MAX_SEGMENTS=$MAX_SEGMENTS -e MAX_WORKERS=$MAX_WORKERS -v /root/job/gcs_bucket:/app/gcs_bucket  gcr.io/$PROJECT_ID/$JOB_NAME:latest
/usr/bin/gcloud compute instances stop $INSTANCE --zone $ZONE