from fastapi import APIRouter, Response, Depends
import logging
import requests, os

router = APIRouter()
logger = logging.getLogger(__name__)

def get_admin_url():
    admin_url = os.getenv("KONG_ADMIN_URL")
    return admin_url

kong_admin_url = get_admin_url()

# kong_admin_url = "http://localhost:8080"
@router.post("/{id}")
def create_acl(id: str, subscribed_api: str, response:Response):
	try:
		create_acl_url = f"{kong_admin_url}/consumers/{id}/acls"
		create_acl_payload = {"group": f"api_scfi_{subscribed_api}_route_group"}
		resp = requests.post(create_acl_url, data=create_acl_payload)
		if resp.status_code == 201:
			response.status_code = resp.status_code
			return resp.status_code
		
		else:
			logger.info(f"Unable to create customer in acl bcz {resp.status_code}.")
			response.status_code = resp.status_code
			return resp.status_code
			
	
	except Exception as e:
		logger.error(f"Error: {e}")
		response.status_code = 500
		return {"error": str(e)}
	
	
	
@router.delete("/{id}")
def delete_acl(id: str, response: Response, subscribed_api: str):
	try:
		delete_acl_url = f"{kong_admin_url}/consumers/{id}/acls/api_scfi_{subscribed_api}_route_group"
		resp = requests.delete(delete_acl_url)
		if resp == 204:
			response.status_code = resp.status_code
			return resp.status_code
		else:
			logger.info(f"unable to delete acl for consumer: {id} from group: api_scfi_{subscribed_api}_route_group, status code: {resp.status_code}.")
			response.status_code = resp.status_code
			return resp.status_code

	
	except Exception as e:
		logger.error(f"Error: {e}")
		response.status_code = 500
		return {"error": str(e)}