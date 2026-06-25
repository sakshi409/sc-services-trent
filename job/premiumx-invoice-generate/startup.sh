#!/bin/bash
sudo su
INSTANCE="premiumx-invoicing-job"
ZONE="northamerica-northeast2-a"
JOB_NAME="premiumx-invoice-generate"
ENVIRONMENT="develop"
PROJECT=`gcloud config get project`
docker run --pull=always -e ENVIRONMENT=$ENVIRONMENT gcr.io/$PROJECT/$JOB_NAME:latest
/usr/bin/gcloud compute instances stop $INSTANCE --zone $ZONE