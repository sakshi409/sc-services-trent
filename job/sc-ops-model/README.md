1. Create vm

2. Move files to "/root/job"

3. Install Pip
apt-get install python3-pip

4. Install gcs-fuse
https://github.com/GoogleCloudPlatform/gcsfuse/blob/master/docs/installing.md

5. run vm_start_script.sh

6. VM startup script commands
#!/bin/bash
sudo su 
/usr/bin/bash /root/job/vm_start_script.sh  1.0
/usr/bin/gcloud compute instances stop sc-ops-model  --zone us-central1-a