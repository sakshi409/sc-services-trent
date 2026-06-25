from fastapi import APIRouter, Response, Depends
import logging
import requests
import google.auth
from google.oauth2 import service_account
import google.auth.transport.requests
from openapi_server.shared.config import settings
# from google.auth import compute_engine



router = APIRouter()
logger = logging.getLogger(__name__)
organization = f"organizations/{settings.PROJECT_ID}"
scopes = ['https://www.googleapis.com/auth/cloud-platform']

# get google credentials
# if settings.PROD_ENV:
# 	credentials, your_project_id = google.auth.default(scopes=scopes)
# else:
	# credentials = service_account.Credentials.from_service_account_file('sc-primaryworkspace-347ed18e2897.json', scopes=scopes)
	
credentials = service_account.Credentials.from_service_account_file('service_account/key.json', scopes=scopes)
# credentials, your_project_id = google.auth.default(scopes=scopes)


# list all the apiproducts
@router.get("/")
def apiproducts(response:Response):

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
	r = requests.get(f"https://apigee.googleapis.com/v1/{organization}/apiproducts", headers=headers, params=params)
	if r.status_code == 200:
		logger.info("Successfully shown all the apiproducts.")
		if r.json():
			return {"results": r.json()["apiProduct"]}
		else:
			return {"results": []}
	else:
		logger.info(f"Unable to fetch apiproducts bcoz of status code {r.status_code}.")
		response.status_code = r.status_code
		return
	