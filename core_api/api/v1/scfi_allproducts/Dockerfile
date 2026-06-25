FROM tiangolo/uvicorn-gunicorn-fastapi:python3.8

ENV PYTHONPATH "${PYTHONPATH}:/"
ENV PORT=8000

RUN pip install --upgrade pip

WORKDIR "/app"

COPY ./src/openapi_server/shared/requirements.txt /app/

RUN pip install -r requirements.txt

COPY ./src /app

COPY ./entrypoint.sh /app/

COPY ./ORIGIN_DESTINATIONS_CONFIG.json /app/config/ORIGIN_DESTINATIONS_CONFIG.json

COPY ./src/openapi_server/shared/alembic /app/alembic/

COPY ./src/openapi_server/shared/alembic.ini /app/alembic.ini

#run entrypoint.sh
RUN chmod +x ./entrypoint.sh
ENTRYPOINT ["./entrypoint.sh"]
