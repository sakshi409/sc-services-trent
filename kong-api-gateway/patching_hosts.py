import requests
kong_admin_url = "http://127.0.0.1:8080"
host_url = {'host': "34.133.155.226"}
url = f'{kong_admin_url}/services'
response = requests.get(url)

if response.status_code == 200:
    services = response.json()
    
    for service in services['data']:
        service_id = service['id']
        service_url = f'{kong_admin_url}/services/{service_id}'
        response2 = requests.get(service_url, json=host_url)
        if response2.status_code == 200:
            print(f"Updated host_name for service ID {service_id} to {host_url}")
        else:
            print(f"Failed to update host_name for service ID {service_id}: {response2.text}")
    
else:
    print(f"Failed to retrieve services: {response.text}")
