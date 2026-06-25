#!/bin/bash

echo "starting server"
echo "---------------------------------"
# echo "running alembic upgrade"
# alembic upgrade head
echo "---------------------------------"
echo "running uvicorn"
uvicorn openapi_server.main:app --host 0.0.0.0 --port 8000 --reload

exec "$@"