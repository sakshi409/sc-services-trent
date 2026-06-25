# Install

## configure cloud sql
create database, user, password in cloud sql


## update cloud sql configuration
pg_database with database name in configuration yaml
kong_pg_user with user in below command
kong_pg_password with password in below command
pg_host with cloudsql private ip in below command


## connect to gke cluster
gcloud container clusters get-credentials sc-coreservices --zone us-central1-c --project sc-primaryworkspace

## create a kong namespace in kubernetes
kubectl create namespace kong

## create a kubernetes secret config
kubectl create secret generic kong-config-secret -n kong \
    --from-literal=portal_session_conf='{"storage":"kong","secret":"super_secret_salt_string","cookie_name":"portal_session","cookie_same_site":"Lax","cookie_secure":false}' \
    --from-literal=admin_gui_session_conf='{"storage":"kong","secret":"super_secret_salt_string","cookie_name":"admin_session","cookie_same_site":"Lax","cookie_secure":false}' \
    --from-literal=pg_host="192.168.77.3" \
    --from-literal=kong_admin_password=kong \
    --from-literal=kong_pg_user=kong \
    --from-literal=kong_pg_password=Kong@123 \
    --from-literal=password=kong


## create a kubernetes secret free license
 kubectl create secret generic kong-enterprise-license --from-literal=license="'{}'" -n kong --dry-run=client -o yaml | kubectl apply -f -


## create a kubernetes secrets for firebase-jwt 
kubectl create secret generic  kong-plugin-jwt-firebase --from-file=jwt-firebase -n kong

# Install cert Manager


# Deploy Kong Gateway

## Add the Kong Helm repo
helm repo add kong https://charts.konghq.com ; helm repo update

## Install Kong
helm install quickstart kong/kong --namespace kong --values ./quickstart.yaml

## Check pod and services
kubectl get pods -n kong
kubectl get services -n kong

## Port forwarding 
kubectl port-forward -n kong service/quickstart-kong-admin 8080:8111

## Get kong proxy external ip
kubectl get services -n kong

## Update the adding_services script
with project_id, host_url, api_url

## Adding services, routes and plugin
python3 adding_services.py


# Update the plugin

## Delete the old plugin secret
kubectl delete secret kong-plugin-jwt-firebase -n kong 

## Create the plugin secret
kubectl create secret generic  kong-plugin-jwt-firebase --from-file=jwt-firebase -n kong

## Delete the kong gateway pod
kubectl get pods -n kong 
kubectl delete pod <POD_Name> -n kong


# Update the configuration

## helm upgrade 
helm upgrade -f ./quickstart.yaml quickstart kong/kong -n kong


# Checking the Issue in kong

## pod level issue
kubectl get pods -n kong 
kubectl describe pod  -n kong <POD_Name>

## kong ingress level issue
kubectl get pods -n kong 
kubectl logs -n kong <POD_Name> -c ingress-controller


## kong proxy level issue
kubectl get pods -n kong 
kubectl logs -n kong <POD_Name> -c proxy



# SSL Kong [#reference](https://support.konghq.com/support/s/article/How-to-setup-Kong-to-serve-an-SSL-certificate-for-API-requests)

## Update DNS configuration with kong ip

1. Go to godaddy.com
2. go to "DNS Management" or "Manage DNS" for farex.ai
3. add a new record
Type: A
Name: api
Value: <GATE_WAY_IP>

## Generate private_key and crt

### Using ssl.com

1. Use ssl.com to generate-csr and private key 

2. Use openssl eg host = api.farex.ai

-> generate private key

`openssl genrsa -out api.farex.ai.key 2048`

-> genereate csr

`openssl req -new -key api.farex.ai.key -out api.farex.ai.csr`

3. Sign the certificate with our CA. Note, if you are using a well known CA to generate the certificate then you will send them the CSR and they will provide the certificate. Your chosen CA will have details on the exact process they use for certificate generation.

4. Once you have chained.crt


### Using  let's Encrypt (90 days validity)

1. Use Certbot to request for domain Auth verification

`sudo certbot certonly --manual -d api-qa.farex.ai  --preferred-challenges dns`

2. Do domain Auth verification, using the steps provided

3. Once Complete, you will have chained crt and private key at let's encrypt default directory.

OSX Path: `/etc/letsencrypt/live/api-qa.farex.ai`

## Updating the crt and private key

1. Generate base64 of generated api.farex.ai.pem and api.farex.ai.key file using command

`openssl base64 -in chained.crt`
`openssl base64 -in api.farex.ai.key`

2. Add that in secret_key.yaml file
    tls.crt with base64 of crt file and tls.key with base64 of key file.

3. Uncomment the lines "ssl_cert", "ssl_cert_key", "secretVolumes"  yaml and upgrade the chart using:

`helm upgrade -f ./quickstart.yaml quickstart kong/kong -n kong`

4. Make sure the host property while adding a service is correctly defined with "api.farex.ai".