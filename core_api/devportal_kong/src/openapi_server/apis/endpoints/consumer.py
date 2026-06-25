from fastapi import APIRouter, Response, Depends
import logging
import requests, os

router = APIRouter()
logger = logging.getLogger(__name__)

def get_admin_url():
    admin_url = os.getenv("KONG_ADMIN_URL")
    return admin_url

kong_admin_url = get_admin_url()

@router.post("/{id}")
def create_consumer(id: str, response:Response):
	try:
		create_consumer_url = f"{kong_admin_url}/consumers/"
		create_consumer_payload = {"username": id}
		resp = requests.post(create_consumer_url, data=create_consumer_payload)
		print("response1 status code", resp.status_code)
		
		if resp.status_code == 201:
			response.status_code = resp.status_code
			return resp.status_code
		
		else:
			logger.info(f"Unable to create customer bcz {resp.status_code}.")
			response.status_code = resp.status_code
			return resp.status_code
			
	
	except Exception as e:
		logger.error(f"Error: {e}")
		response.status_code = 500
		return {"error": str(e)}
	
@router.delete("/{id}")
def delete_consumer(id: str, response:Response):
	try:
		create_consumer_url = f"{kong_admin_url}/consumers/{id}"
		resp = requests.delete(create_consumer_url)
		print("response1 status code", resp.status_code)
		
		if resp.status_code == 204:
			response.status_code = resp.status_code
			return resp.status_code
		
		else:
			logger.info(f"Unable to create customer bcz {resp.status_code}.")
			response.status_code = resp.status_code
			return resp.status_code
			
	
	except Exception as e:
		logger.error(f"Error: {e}")
		response.status_code = 500
		return {"error": str(e)}