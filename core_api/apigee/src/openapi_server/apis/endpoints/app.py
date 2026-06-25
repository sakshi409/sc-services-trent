from decimal import DivisionByZero
from fastapi import APIRouter, Response, Depends, HTTPException, Header
import logging
import requests
import google.auth
from google.oauth2 import service_account
import google.auth.transport.requests
from openapi_server.shared.config import settings
from .schemas.developer_app import CreateDeveloperApp, UpdateDeveloperApp, CreateAppRequest, UpdateAppRequest, Credential
import json
import urllib.parse

router = APIRouter()

logger = logging.getLogger(__name__)

organization = f"organizations/{settings.PROJECT_ID}"
scopes = ['https://www.googleapis.com/auth/cloud-platform']

# get google credentials
credentials = service_account.Credentials.from_service_account_file('service_account/key.json', scopes=scopes)

@router.get("/{id}")
def get_app(id: str, response:Response, email: str = Header()):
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
	# params = {"expand": True}
	r = requests.get(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}", headers=headers)
	if r.status_code == 200:
		logger.info("Successfully added the app.")
		return {"results": r.json()}
	else:
		logger.info(f"Unable to fetch apps bcoz of status code {r.status_code}.")
		response.status_code = r.status_code
		return
	

@router.post("/")
def create_app(app: CreateAppRequest, response:Response, email: str = Header()):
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

	data: CreateDeveloperApp = {"name": app.name, "apiProducts": app.apiProducts, "attributes": [{"name": "Description", "value": app.description if app.description else " "}]}

	r = requests.post(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps", headers=headers, data=json.dumps(data))
	if r.status_code == 201:
		logger.info("Successfully added the app.")
		return {"results": r.json()}
	else:
		logger.info(f"Unable to create app bcoz of status code {r.status_code}.")
		response.status_code = r.status_code
		return

@router.put("/{id}")
def update_app(id: str, app: UpdateAppRequest, response:Response, email: str = Header()):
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
	
	data = {"value": app.description}
	try:
		r = requests.get(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}", headers=headers)
		if r.status_code == 200:
			data= r.json()
		else:
			logger.error(f"Unable to fetch app status code {r.status_code}")
			response.status_code = 500
			return

		if "attributes" in data and len(data["attributes"]):
			for attribute in data["attributes"]:
				if attribute["name"] == "Description":
					if attribute["value"] != app.description:
						r = requests.post(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}/attributes/Description", headers=headers, data=json.dumps({"name": "Description", "value": app.description if app.description else " "}))
						if r.status_code != 200:
							logger.error(f"Unable to update app status code {r.status_code}")
							response.status_code = 500
							return


		current_products = set()
		reqs_products = set(app.apiProducts)
		if "credentials" in data and data["credentials"]:
			for credential in data["credentials"]:
				if "apiProducts" in credential and credential["apiProducts"]:
					for apiProduct in credential["apiProducts"]:
						current_products.add(apiProduct["apiproduct"])
			
			insert_products = reqs_products - current_products
			remove_products = current_products - reqs_products

			if len(insert_products) or len(remove_products):
				body: Credential ={"apiProducts": list(insert_products)}
				headers.update({"Content-Type": "application/json"})
				for cred in data["credentials"]:
					if len(insert_products):
						r = requests.post(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}/keys/{cred['consumerKey']}", headers=headers, data=json.dumps(body))
						if r.status_code != 200:
							logger.error(f"Unable to update product from credential status code {r.status_code}")
							response.status_code = 500
							return
					if len(remove_products):
						for product in remove_products:
							r = requests.delete(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}/keys/{cred['consumerKey']}/apiproducts/{product}", headers=headers)
							if r.status_code != 200:
								logger.error(f"Unable to delete product from credential status code {r.status_code}")
								response.status_code = 500
								return	

		r.status_code = 204
		return 
	except Exception as e:
		logger.info(f"Exception {e}")
		raise HTTPException(500, "Internal Server Error.")
					
@router.delete("/{id}")
def delete_app(id: str,response:Response, email: str = Header()):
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


	r = requests.delete(f"https://apigee.googleapis.com/v1/{organization}/developers/{email}/apps/{id}", headers=headers)
	if r.status_code == 200:
		logger.info("Successfully deleted the app.")
		return {"results": r.json()}
	else:
		logger.info(f"Unable to delete app bcoz of status code {r.status_code}.")
		response.status_code = r.status_code
		return

