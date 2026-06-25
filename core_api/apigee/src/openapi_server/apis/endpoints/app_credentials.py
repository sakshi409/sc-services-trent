from fastapi import APIRouter, Response, Depends, HTTPException, Header
import logging
import requests
import google.auth
from google.oauth2 import service_account
import google.auth.transport.requests
from openapi_server.shared.config import settings
from .schemas.app_credentials import DeleteAppKeyRequest, CreateAppKeyRequest, UpdateApiProductRequest
import urllib.parse
import json
import random
import string

router = APIRouter()

logger = logging.getLogger(__name__)

organization = f"organizations/{settings.PROJECT_ID}"
scopes = ['https://www.googleapis.com/auth/cloud-platform']

# get google credentials
credentials = service_account.Credentials.from_service_account_file('service_account/key.json', scopes=scopes)

def consumer_keys(size, chars=string.digits + string.ascii_letters):
	return ''.join(random.choice(chars) for _ in range(size))

@router.delete("/{id}")
def delete_key(id: str, req: DeleteAppKeyRequest, response:Response, email: str = Header()):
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
	r = requests.delete(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}/keys/{req.consumerKey}", headers=headers)
	if r.status_code == 200:
		r = requests.get(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}", headers=headers)
		if r.status_code != 200:
			logger.critical(f"Error while fetching api details {r.text}")
			HTTPException(500, "Something went wrong")
		return {"results": r.json()}
	else:
		logger.info(f"Unable to delete key bcoz of status code {r.status_code}.")
		response.status_code = r.status_code
		return

@router.post("/{id}")
def create_key(id: str, app: UpdateApiProductRequest, response:Response, email: str = Header()):
	email =  urllib.parse.quote_plus(email)
	try:
		if not credentials.valid:
			auth_req = google.auth.transport.requests.Request()
			credentials.refresh(auth_req)
	except Exception as e:
		logger.error(f"Error while getting google creds {e}")
		response.status_code = 401
		return

	consumerKey = consumer_keys(48)
	consumerSecret = consumer_keys(64)
	headers = {"Authorization": f"Bearer {credentials.token}", "Content-Type": "application/json"}
	data: CreateAppKeyRequest = {"consumerKey": consumerKey, "consumerSecret": consumerSecret}
	r = requests.post(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}/keys", headers=headers, data= json.dumps(data))

	if r.status_code != 201:
		logger.info(f"Unable to generate new key bcoz of status code {r.status_code}.")
		response.status_code = r.status_code
		return	
	
	data: UpdateApiProductRequest = { "apiProducts": app.apiProducts}
	params = {"action": "approve"}
	r2 = requests.post(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}/keys/{consumerKey}", headers=headers, data=json.dumps(data), params=params)

	if r2.status_code != 200:
		# delete key as it doesn't has associated apiProducts
		requests.delete(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}/keys/{consumerKey}", headers=headers)	
		logger.critical(f"Error while fetching api details {r2.text}")
		HTTPException(500, "Something went wrong")
		return
	else:
		r = requests.get(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}", headers=headers)
		if r.status_code != 200:
			logger.critical(f"Error while fetching api details {r.text}")
			HTTPException(500, "Something went wrong")
		return {"results": r.json()}