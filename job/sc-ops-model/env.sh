#!/bin/bash

# project conf
export GCLOUD_PROJECT="sc-primaryworkspace"

# gcs conf
export BUCKET_NAME="sc-ops-models"
export BUCKET_DIR="1.0"

# cloudsql conf
export INSTANCE="sc-ops-db"
export DATABASE="sc-services"
export USERNAME="drupal_user"
export PASSWORD="Drupal@123"
export HOST="192.168.77.3"
export PORT="5432"

# db conf

export MODEL_COEFF_TABLE="model_coefficients"
export SEASON_DEFF_TABLE="season_definition"