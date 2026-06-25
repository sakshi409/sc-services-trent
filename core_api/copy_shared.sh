#!/bin/bash

declare -a arr=("api/v1/scfi_populardestinations" "api/v1/scfi_allproducts" "api/v1/scfi_track" "api/v1/scfi_date" "api/v1/scfi_filter" "api/v1/scfi_meeting" "api/v1/scfi_price" "api/v1/scfi_score" "api/v1/scfi_trend" "api/v1/scfi_trendsummary" "devportal_kong" "api/v1/scpx_offers" "api/v1/scpx_flights" "api/v1/scpx_orders" "api/v1/scpx_refunds")

for i in "${arr[@]}"
do
   cp -r shared/* $i/src/openapi_server/shared/
done