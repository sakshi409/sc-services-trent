1. Create GCS BUCKET. eg. "sc-ops-prices"

2. Authorize cloudsql service_account for importing data from gcs.
gsutil iam ch serviceAccount:p1089268581214-88n9p3@gcp-sa-cloud-sql.iam.gserviceaccount.com:roles/storage.legacyBucketWriter gs://sc-search-archive-qa
gsutil iam ch serviceAccount:p1089268581214-88n9p3@gcp-sa-cloud-sql.iam.gserviceaccount.com:roles/storage.objectViewer gs://sc-search-archive-qa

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

4. Update the startup script

5. VM startup script commands
#!/bin/bash
sudo su 
/usr/bin/bash /root/job/vm_start_script.sh
/usr/bin/gcloud compute instances stop sc-search-archival  --zone us-central1-a

