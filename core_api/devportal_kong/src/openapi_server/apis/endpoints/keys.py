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

@router.get("/")
def list_of_auth_keys(consumer_id: str, response:Response):
	endpoint_url = f"{kong_admin_url}/consumers/{consumer_id}/key-auth"
	try:
		resp = requests.get(endpoint_url)
		if resp.status_code == 200:
			logger.info(f"Successfully shown all key-auths for consumer_id:{consumer_id}.")
			keys_list = []
			response_json = resp.json()
			for data in response_json['data']:
				keys_list.append(data['key'])
			return {"results": 
		   				{"consumer_id": consumer_id,
						"key_auth_id_list": keys_list}
			}
		else:
			logger.info(f"Unable to fetch key-auths bcz {resp.status_code}.")
			response.status_code = resp.status_code
			return resp.status_code
					
	except Exception as e:
		logger.error(f"Error: {e}")
		response.status_code = 500
		return {"error": str(e)}
	

@router.post("/")
def create_key_auth(consumer_id: str, response:Response):
	try:
		create_key_auth_url = f"{kong_admin_url}/consumers/{consumer_id}/key-auth"
		resp = requests.post(create_key_auth_url)
		if resp.status_code == 201:
			response.status_code = resp.status_code
			response_json = resp.json()
			return {"results": 
		   				{"consumer_id": consumer_id,
						"key_auth_id": response_json['key']}
			}
		
		else:
			logger.info(f"Unable to create key-auths bcz {resp.status_code}.")
			response.status_code = resp.status_code
			return resp.status_code
	
	except Exception as e:
		logger.error(f"Error: {e}")
		response.status_code = 500
		return {"error": str(e)}
	
@router.delete("/{id}")
def delete_auth_key(id: str, response:Response, consumer_id: str):
	try:
		delete_key_auth_url = f"{kong_admin_url}/consumers/{consumer_id}/key-auth/{id}"
		resp = requests.delete(delete_key_auth_url)
		if resp == 204:
			response.status_code = resp.status_code
			return resp.status_code
		else:
			logger.info(f"unable to delete auth key for consumer: {consumer_id} and auth ket: {id} {resp.status_code}.")
			response.status_code = resp.status_code
			return resp.status_code

	except Exception as e:
		logger.error(f"Unable to fetch key-auths bc {e}")
		response.status_code = 404
		return {"error": str(e)}