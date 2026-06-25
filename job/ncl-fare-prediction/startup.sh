#!/bin/bash
sudo su
INSTANCE="sc-ops-ncl"
ZONE="us-central1-a"
JOB_NAME="ncl-fare-prediction"
ENVIRONMENT="develop"
PROJECT=`gcloud config get project`
docker run --pull=always --privileged -e ENVIRONMENT=$ENVIRONMENT gcr.io/$PROJECT/$JOB_NAME:latest
/usr/bin/gcloud compute instances stop $INSTANCE --zone $ZONE