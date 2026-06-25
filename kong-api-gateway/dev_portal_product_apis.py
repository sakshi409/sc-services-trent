import requests
kong_admin_url = "http://127.0.0.1:8080"
host_url = ["api-qa.farex.ai","35.225.227.179"]
api_url = "http://10.128.0.16"
project_id = "seatcash-qa" #seatcash-qa/seatcash-prod
service_list = [
                {'name': 'api_scfi_price', 'paths': '/api/v1/scfi/price', 'service_path': '/scfi/price'}, 
                {'name': 'api_scfi_score', 'paths': '/api/v1/scfi/score', 'service_path': '/scfi/score'},
                {'name': 'api_scfi_summary', 'paths': '/api/v1/scfi/summary', 'service_path': '/scfi/summary'},
                {'name': 'api_scfi_trend', 'paths': '/api/v1/scfi/trend', 'service_path': '/scfi/trend'},
                {'name': 'api_scfi_all_products', 'paths': '/api/v1/scfi/all_products', 'service_path': '/scfi/all_products'},
                {'name': 'api_scfi_track', 'paths': '/api/v1/scfi/track', 'service_path': '/scfi/track'}, 
                {'name': 'api_scfi_meeting', 'paths': '/api/v1/scfi/meeting', 'service_path': '/scfi/meeting'}
                ]


def initialize():
    for service in service_list:
        service_name = service["name"]
        service_paths = service['service_path']
        route_path = service['paths']
        service_data = {
            "name": service_name,
            "url": f"{api_url}/api/v1{service_paths}/"
        }
        plugin_data1 = {'name': 'key-auth', "config.key_names": [
            "x-apikey"
        ],
        "config.run_on_preflight": "false"}
        plugin_data = {'name': 'cors'}
        plugin_data2 = {'name': 'acl',
                       'config.allow': f'{service_name}_route_group',
                        'config.hide_groups_header': 'true'}
        plugin_data3 = {
                            "name": "request-transformer",
                            "config.add.headers": "user-id:$(headers['x-consumer-username'])"
                        }
        
        response = requests.post(f"{kong_admin_url}/services", data=service_data)
        if response.status_code == 201:
            print("Service:", response.text)
            route_data = {
                "paths[]": f"{route_path}",
                "name": f"{service_name}_route",
                "service.id": response.json()["id"],
                'hosts': host_url,
                'methods': ['GET', 'OPTIONS', 'POST', 'DELETE']
            }
            response2 = requests.post(f"{kong_admin_url}/routes", data = route_data)
            if response2.status_code == 201:
                print("route:", response2.text)
                
                response3 = requests.post(f"{kong_admin_url}/routes/{service_name}_route/plugins", data=plugin_data1)
                if response3.status_code == 201:
                    print("plugin:", response3.text)
                    response4 = requests.post(f"{kong_admin_url}/routes/{service_name}_route/plugins", data=plugin_data)
                    if response4.status_code == 201:
                        print("plugin:", response4.text)
                        response5 = requests.post(f"{kong_admin_url}/routes/{service_name}_route/plugins", data=plugin_data2)
                        if response5.status_code == 201:
                            print("plugin:", response5.text)
                            response6 = requests.post(f"{kong_admin_url}/routes/{service_name}_route/plugins", data=plugin_data3)
                            if response6.status_code == 201:
                                print("plugin:", response6.text)
                            else:
                                print("Error5:", response6.status_code, response6.text)
                        else:
                            print("Error5:", response5.status_code, response5.text)
                    
                    else:
                        print("Error4:", response4.status_code, response4.text)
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


cleanup()
initialize()

