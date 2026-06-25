#!/bin/bash
sudo su
INSTANCE="premiumx-send-reminder"
ZONE="northamerica-northeast1-a"
JOB_NAME="premiumx-send-reminder"
ENVIRONMENT="develop"
PROJECT=`gcloud config get project`
docker run --pull=always -e ENVIRONMENT=$ENVIRONMENT gcr.io/$PROJECT/$JOB_NAME:latest
/usr/bin/gcloud compute instances stop $INSTANCE --zone $ZONE