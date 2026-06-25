1. Create GCS BUCKET. eg. "sc-ops-prices"

2. Authorize cloudsql service_account for importing data from gcs.
gsutil iam ch serviceAccount:p13860256308-uzvr75@gcp-sa-cloud-sql.iam.gserviceaccount.com:roles/storage.legacyBucketWriter gs://sc-ops-prices
gsutil iam ch serviceAccount:p13860256308-uzvr75@gcp-sa-cloud-sql.iam.gserviceaccount.com:roles/storage.objectViewer gs://sc-ops-prices

3. Create VM with following 

a. service account roles:
Compute Instance Admin (v1)
Cloud SQL Admin
Logs Writer
Service Account User
Storage Admin

b. Cloud API access scope:
Cloud Platform: Enabled
Cloud SQL: Enabled
Stackdriver Logging API: Write Only
Stackdriver Monitoring API: Write Only
Stackdriver Trace: Write Only
Storage: Read Write

3. Install Pip
apt-get install python3-pip

4. Install gcs-fuse
https://github.com/GoogleCloudPlatform/gcsfuse/blob/master/docs/installing.md

5. Update the startup script

6. VM startup script commands
#!/bin/bash
sudo su 
/usr/bin/bash /root/job/vm_start_script.sh  $(date +'%Y-%m-%d')
/usr/bin/gcloud compute instances stop sc-price-ops  --zone us-central1-a

docker build -t gcr.io/{PROJECT_ID}/{INSTANCE_ID}:latest .
docker push gcr.io/{PROJECT_ID}/{INSTANCE_ID}:latest

docker build -t gcr.io/seatcash-qa/sc-ops-price:latest .