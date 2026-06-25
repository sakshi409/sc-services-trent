#!/bin/bash

# project conf
export GCLOUD_PROJECT="seatcash-prod"

# gcs conf
# export BUCKET_NAME="sc-ops-prices"
# export BUCKET_DIR="infare_price"
export BUCKET_NAME="sc-prod-twaipoller"
export BUCKET_DIR="FaresData"

# cloudsql conf
export INSTANCE="sc-ops-db"
export DATABASE="sc-services"
export USERNAME="sc-ops-db-user23"
export PASSWORD='CfnCBo}4J]k+Xtq{'
export HOST="10.122.17.3"
export PORT="5432"

# db conf

# export MAIN_TABLE="infare_prices"
# export TEMP_TABLE="infare_prices_temp"
export SC_TWAI_SEARCH_REQUEST_TABLE="sc_twai_search_request"
export SC_TWAI_RESPONSE_TABLE="sc_twai_response"