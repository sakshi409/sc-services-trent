from fastapi import APIRouter

from .endpoints import apiproducts
from .endpoints import rateplans 
from .endpoints import apps 
from .endpoints import app 
from .endpoints import app_credentials 
from .endpoints import subscribed_products 

apigee_api_router = APIRouter()
apigee_api_router.include_router(apiproducts.router, prefix="/products", tags=["apiproducts"])
apigee_api_router.include_router(rateplans.router, prefix="/rateplans", tags=["rateplans"])
apigee_api_router.include_router(apps.router, prefix="/apps", tags=["apps"])
apigee_api_router.include_router(app.router, prefix="/app", tags=["app"])
apigee_api_router.include_router(app_credentials.router, prefix="/appkey", tags=["appkey"])
apigee_api_router.include_router(subscribed_products.router, prefix="/subscribed_products", tags=["subscribed_products"])