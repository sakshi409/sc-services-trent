1. Create GCS BUCKET. eg. "sc-qa-twaipoller"

2. Authorize cloudsql service_account for importing data from gcs.
gsutil iam ch serviceAccount:p13860256308-uzvr75@gcp-sa-cloud-sql.iam.gserviceaccount.com:roles/storage.legacyBucketWriter gs://sc-qa-twaipoller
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
sudo apt install python3-pip

4. Install gcs-fuse
https://github.com/GoogleCloudPlatform/gcsfuse/blob/master/docs/installing.md


sudo apt install python3-pip

vim initial_setup.sh
chmod +x initial_setup.sh
sudo ./initial_setup.sh

docker --version

export GCSFUSE_REPO=gcsfuse-`lsb_release -c -s`
echo "deb [signed-by=/usr/share/keyrings/cloud.google.asc] https://packages.cloud.google.com/apt $GCSFUSE_REPO main" | sudo tee /etc/apt/sources.list.d/gcsfuse.list
curl https://packages.cloud.google.com/apt/doc/apt-key.gpg | sudo tee /usr/share/keyrings/cloud.google.asc
export GCSFUSE_REPO=gcsfuse-`lsb_release -c -s`
echo "deb https://packages.cloud.google.com/apt $GCSFUSE_REPO main" | sudo tee /etc/apt/sources.list.d/gcsfuse.list
curl https://packages.cloud.google.com/apt/doc/apt-key.gpg | sudo apt-key add -


sudo apt-get update
sudo apt-get install gcsfuse

gcsfuse --version



5. Update the startup script

6. VM startup script commands
#!/bin/bash
sudo su
INSTANCE=sc-twai-pg-ops
ZONE="us-central1-a"
JOB_NAME="sc-twai-pg-ops"
BUCKET_NAME="sc-qa-twaipoller"
BUCKET_DIR="FaresData"
MAX_WORKERS="6"
PROJECT_ID=`gcloud config get project`
/usr/bin/gcsfuse --implicit-dirs $BUCKET_NAME /root/job/gcs_bucket
docker run --pull=always -e BUCKET_DIR=$BUCKET_DIR -e BUCKET_NAME=$BUCKET_NAME -e  PROJECT_ID=$PROJECT_ID  -e  DATASET_ID=$DATASET_ID  \
     -e  TABLE_ID=$TABLE_ID -e MAX_WORKERS=$MAX_WORKERS -v /root/job/gcs_bucket:/app/gcs_bucket  gcr.io/$PROJECT_ID/$JOB_NAME:latest
/usr/bin/gcloud compute instances stop $INSTANCE --zone $ZONE


# docker command for Build and push the image 
docker build -t gcr.io/{PROJECT_ID}/{INSTANCE_ID}:latest .
docker push gcr.io/{PROJECT_ID}/{INSTANCE_ID}:latest

docker build -t gcr.io/seatcash-qa/sc-twai-pg-ops:latest .
docker push gcr.io/seatcash-qa/sc-twai-pg-ops:latest
