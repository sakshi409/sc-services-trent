#!/bin/bash
sudo su
INSTANCE=sc-price-ops
ZONE="us-central1-a"
JOB_NAME="sc-ops-price"
ENVIRONMENT="develop"
BUCKET_NAME="sc-ops-prices"
BUCKET_DIR="infare_optimized_schema"
MAIN_TABLE="infare_prices"
USERNAME="drupal_user"
PASSWORD="Drupal@123"
PROJECT=`gcloud config get project`
/usr/bin/gcsfuse --implicit-dirs $BUCKET_NAME /root/job/gcs_bucket/
docker run --pull=always -e ENVIRONMENT=$ENVIRONMENT  -e  BUCKET_NAME=$BUCKET_NAME  -e  MAIN_TABLE=$MAIN_TABLE  \
     -e  USERNAME=$USERNAME  -e  PASSWORD=$PASSWORD -v /root/job/gcs_bucket:/app/gcs_bucket  gcr.io/$PROJECT/$JOB_NAME:latest 2023-06-20
/usr/bin/gcloud compute instances stop $INSTANCE --zone $ZONE