#!/bin/bash

echo "VM started at $(date +"%Y-%m-%d_%H:%M:%S %s ")"

# echo "Adding env variables" 
# set -a
# source /root/job/.env
# set +a

echo "Install requirements" 
/usr/bin/pip install -r /root/job/track-price-scanner/requirements.txt

echo "Running script" 
/usr/bin/python3 /root/job/track-price-scanner/main.py $1

echo "VM stopped at $(date +"%Y-%m-%d_%H:%M:%S %s ")"
