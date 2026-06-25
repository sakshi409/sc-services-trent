#!/bin/bash
sudo su
INSTANCE="sc-track-job"
ZONE="us-central1-a"
JOB_NAME="track-price-scanner"
ENVIRONMENT="develop"
PROJECT=`gcloud config get project`
docker run --pull=always -e ENVIRONMENT=$ENVIRONMENT gcr.io/$PROJECT/$JOB_NAME:latest
/usr/bin/gcloud compute instances stop $INSTANCE --zone $ZONE