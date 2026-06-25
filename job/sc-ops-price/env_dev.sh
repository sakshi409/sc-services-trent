#!/bin/bash

# project conf
export GCLOUD_PROJECT="sc-primaryworkspace"

# gcs conf
export BUCKET_NAME="sc-ops-prices"
export BUCKET_DIR="infare_price"

# cloudsql conf
export INSTANCE="sc-ops-db"
export DATABASE="sc-services"
export USERNAME="drupal_user"
export PASSWORD="Drupal@123"
export HOST="192.168.77.3"
export PORT="5432"

# db conf

export MAIN_TABLE="infare_prices"
export TEMP_TABLE="infare_prices_temp"