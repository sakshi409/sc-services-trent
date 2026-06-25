from fastapi import APIRouter

from .endpoints import keys
from .endpoints import consumer
from .endpoints import acl


devportal_kong_router = APIRouter()
devportal_kong_router.include_router(keys.router, prefix="/keys", tags=["keys"])
devportal_kong_router.include_router(consumer.router, prefix="/admin/consumer", tags=["consumer"])
devportal_kong_router.include_router(acl.router, prefix="/admin/acl", tags=["acl"])
