import requests
kong_admin_url = "http://35.193.50.197:8111"
host_url = ["api-qa.farex.ai","35.225.227.179"]
api_url = "http://10.128.0.16"
project_id = "seatcash-qa"
# kong_admin_url = "http://127.0.0.1:8080"
# host_url = ["34.72.255.153", "api.farex.ai"]
# api_url = "http://10.128.15.249"
# project_id = "seatcash-prod"
service_list = [
                 {'name': 'acl', 'paths': '/api/kong/admin/acl', 'service_path': '/devportal_kong/admin/acl', 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False, 'admin': True } },
                 {'name': 'keys', 'paths': '/api/kong/keys', 'service_path': '/devportal_kong/keys', 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False, 'admin': False } },
                 {'name': 'consumer', 'paths': '/api/kong/admin/consumer', 'service_path': '/devportal_kong/admin/consumer', 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False, 'admin': True } },
                ]
firebase_api_key = "AIzaSyBWw_-v6BIGIbjtlnIS2s2RyNbaX_UONtE" #seatcash-qa
# firebase_api_key = "AIzaSyAA_PVwgA56y_H6bkhL8bxRvNZvXrRxnxE"  #seatcash-prod

def initialize():
    for service in service_list:
        service_name = service["name"]
        service_paths = service['service_path']
        route_path = service['paths']
        service_data = {
            "name": service_name,
            "url": f"{api_url}{service_paths}/"
        }
        
        plugin_data = {"name": "jwt-firebase",
                "config.firebase_auth_stripe_role": "false",
                    "config.firebase_auth_plus_header": "false",
                    "config.no_auth_user_id": "false",
                    "config.project_id": project_id,
                    "config.admin": "false",
                    "config.firebase_api_key": firebase_api_key
                    # "config.iss_path": f"sc-gke@{project_id}.iam.gserviceaccount.com"
                }
        response = requests.post(f"{kong_admin_url}/services", data=service_data)
        if response.status_code == 201:
            print("Service:", response.text)
            route_data = {
                "paths[]": f"{route_path}",
                "name": f"{service_name}_route",
                "service.id": response.json()["id"],
                'hosts': host_url,
                'methods': ['GET', 'OPTIONS', 'PUT', 'POST', 'DELETE']
            }
            response2 = requests.post(f"{kong_admin_url}/routes", data = route_data)
            if response2.status_code == 201:
                print("route:", response2.text)
                if service['auth_plugin']:
                    if service['auth_plugin']['user_id']:
                        plugin_data["config.firebase_auth_plus_header"] = "true"
                    if service['auth_plugin']['stripe_role']:
                        plugin_data["config.firebase_auth_stripe_role"] = "true"
                    if service['auth_plugin']['no_auth']:
                        plugin_data["config.no_auth_user_id"] = "true"
                    if service['auth_plugin']['admin']:
                        plugin_data["config.admin"] = "true"
                        plugin_data["config.iss_path"] = f"sc-gke@{project_id}.iam.gserviceaccount.com"
                    
                    response3 = requests.post(f"{kong_admin_url}/services/{service_name}/plugins", data=plugin_data)
                    if response3.status_code == 201:
                        print("plugin:", response3.text)
                    else:
                        print("Error1:", response3.status_code, response3.text)
            else:
                print("Error2:", response2.status_code, response2.text)
        else:
            print("Error3:", service["name"], response.status_code, response.text)
        
    print("task completed")

def cleanup():
    for service in service_list:
        service_name = service["name"]
        response = requests.delete(f"{kong_admin_url}/routes/{service_name}_route")
        if response.status_code != 204:
            print("error", service["name"], response.status_code, response.text)
            continue
        response = requests.delete(f"{kong_admin_url}/services/{service_name}")
        if response.status_code != 204:
            print("error", service["name"], response.status_code, response.text)

    print("Cleanup completed")

# cleanup()
initialize()
