
from typing import Any, Dict, List, Optional, Union
import logging
from pydantic import AnyHttpUrl, BaseSettings, PostgresDsn, validator
import urllib.parse
import os

class EndpointFilter(logging.Filter):
    def __init__(
        self,
        path: str,
        *args: Any,
        **kwargs: Any,
    ):
        super().__init__(*args, **kwargs)
        self._path = path

    def filter(self, record: logging.LogRecord) -> bool:
        return record.getMessage().find(self._path) == -1


log_config = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "()": "uvicorn.logging.DefaultFormatter",
            'format': "[%(asctime)s] %(levelname)s [%(name)s:%(lineno)s] %(message)s",
            'datefmt': "%d/%b/%Y %H:%M:%S"

        },
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
        },
    },
    'root': {
        'level': 'DEBUG',
        'handlers': ['default' ]
    },
}

class Settings(BaseSettings):
    # routes prefix 
    API_V1_STR: str = "/api/v1"
    API_APIGEE_STR: str = "/apigee"
    
    PROJECT_NAME: str = "seatcash"
    PROJECT_ID: str = os.getenv("PROJECT", "sc-primaryworkspace") 
    # BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = []
    PROD_ENV: bool = os.getenv("GKE_APPLICATION", False)

    # @validator("BACKEND_CORS_ORIGINS", pre=True)
    # def assemble_cors_origins(cls, v: Union[str, List[str]]) -> Union[List[str], str]:
    #     if isinstance(v, str) and not v.startswith("["):
    #         return [i.strip() for i in v.split(",")]
    #     elif isinstance(v, (list, str)):
    #         return v
    #     # print(v)
    #     raise ValueError(v)

    POSTGRES_DB: str = os.getenv("SQL_DATABASE","sc-services") 
    POSTGRES_SERVER: str = os.getenv("SQL_HOST", "127.0.0.1") 
    POSTGRES_PORT: str = os.getenv("SQL_PORT", "3308")   
    POSTGRES_USER: str = os.getenv("SQL_USER", "drupal_user") 
    POSTGRES_PASSWORD: str = urllib.parse.quote_plus(os.getenv("SQL_PASSWORD", "Drupal@123")) 
    DATABASE_URI: Optional[PostgresDsn] = None

    @validator("DATABASE_URI", pre=True)
    def assemble_db_connection(cls, v: Optional[str], values: Dict[str, Any]) -> Any:
        if isinstance(v, str):
            return v
        return PostgresDsn.build(
            scheme="postgresql",
            user=values.get("POSTGRES_USER"),
            password=values.get("POSTGRES_PASSWORD"),
            host=values.get("POSTGRES_SERVER"),
            port= values.get("POSTGRES_PORT"),
            path=f"/{values.get('POSTGRES_DB') or ''}",
        )
    

    class Config:
        case_sensitive = True
        env_file = ".env"


settings = Settings()
