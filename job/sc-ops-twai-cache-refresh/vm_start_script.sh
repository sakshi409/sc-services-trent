#!/bin/bash
echo "VM started at $(date +"%Y-%m-%d_%H:%M:%S %s ")"
echo "Running script" 
python3 /app/twai_cache_ops.py $1
echo "VM stopped at $(date +"%Y-%m-%d_%H:%M:%S %s ")"