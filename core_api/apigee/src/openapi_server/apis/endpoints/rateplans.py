from fastapi import APIRouter, Response, Depends
import logging
import requests
import google.auth
from google.oauth2 import service_account
import google.auth.transport.requests
from openapi_server.shared.config import settings

router = APIRouter()

logger = logging.getLogger(__name__)

organization = f"organizations/{settings.PROJECT_ID}"
scopes = ['https://www.googleapis.com/auth/cloud-platform']

# get google credentials
credentials = service_account.Credentials.from_service_account_file('service_account/key.json', scopes=scopes)

# list all the plans
@router.get("/")
def plans(product_name: str, response:Response):
	try:
		if not credentials.valid:
			auth_req = google.auth.transport.requests.Request()
			credentials.refresh(auth_req)
	except Exception as e:
		logger.error(f"Error while getting google creds {e}")
		response.status_code = 401
		return

	headers = {"Authorization": f"Bearer {credentials.token}"}
	params = {"expand": True}
	r = requests.get(f"https://apigee.googleapis.com/v1/{organization}/apiproducts/{product_name}/rateplans", headers=headers, params=params)
	if r.status_code == 200:
		logger.info("Successfully shown all the rateplans.")
		return {"results": r.json()["ratePlans"]}
	else:
		logger.info(f"Unable to fetch rateplans bcoz of status code {r.status_code}.")
		response.status_code = r.status_code
		return
	