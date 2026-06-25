from fastapi import APIRouter, Response, Depends, HTTPException, Header
import logging
import requests
import google.auth
from google.oauth2 import service_account
import google.auth.transport.requests
from openapi_server.shared.config import settings
import json
from typing import Union
import urllib.parse

router = APIRouter()

logger = logging.getLogger(__name__)

organization = f"organizations/{settings.PROJECT_ID}"
scopes = ['https://www.googleapis.com/auth/cloud-platform']

# get google credentials
credentials = service_account.Credentials.from_service_account_file('service_account/key.json', scopes=scopes)

@router.get("/")
def update_app(response:Response,  email: str = Header()):
	email =  urllib.parse.quote_plus(email)
	try:
		if not credentials.valid:
			auth_req = google.auth.transport.requests.Request()
			credentials.refresh(auth_req)
	except Exception as e:
		logger.error(f"Error while getting google creds {e}")
		response.status_code = 401
		return

	headers = {"Authorization": f"Bearer {credentials.token}"}
	r = requests.get(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/subscriptions", headers=headers)
	if r.status_code == 200:
		logger.info("Successfully shown all the apiproducts.")
		if r.json():
			return {"results": r.json()["developerSubscriptions"]}
		else:
			return {"results": []}	
	else:
		logger.info(f"Unable to update product status bcoz of status code {r.status_code}.")
		response.status_code = r.status_code
		return