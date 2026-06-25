# Core-api
## Configure
replace the following:  
%CLOUD_SQL_DB% -> cloudsql database name eg. develop  
%CLOUD_SQL_HOST% -> cloudsql host addr -> eg. 10.10.10.10  
%CLOUD_SQL_PORT% -> cloudsql host port -> 5432  
%CLOUD_SQL_USERNAME% -> cloudsql default user eg. root  
%CLOUD_SQL_PASSWORD% -> cloudsql default user password eg. XXXXXXXX  
%ALLOWED_HOSTS% -> cloud endpoint hostname eg. *  

in core-api.yaml file.
<!-- 
# create gcp-service account
with roles:
roles/logging.logWriter
roles/logging.viewer
roles/datastore.user

download the key and save it as secret_key.json -->

<!-- ## create service-acc-file secret
```kubectl create secret generic gcp-service-acc --from-file=./secret_key.json -n K8S-NAMESPACE``` -->


## Deployment Steps:
1. build docker image
```docker build -t gcr.io/sc-primaryworkspace/sc_core:latest .```

2. push docker image to google image registry
docker push gcr.io/sc-primaryworkspace/sc_core:latest

3. Apply configuration (one time)
```kubectl apply -f ./cloud-sql-secret.yaml``` 

4. create service-acc-file secret
# download the key and save it as key.json
```kubectl create secret generic service-acc --from-file=./key.json```

5. Apply configuration
```kubectl apply -f ./core-api.yaml```  
this will create core-api hpa, deployment, service in default namespace.