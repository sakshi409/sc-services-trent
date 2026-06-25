
# startup script 

#!/bin/bash
sudo su
mkdir -p /root/job/
/usr/bin/gcsfuse --implicit-dirs sc-jobs-dev /root/job/
/usr/bin/bash /root/job/track-price-scanner/vm_start_script.sh  $(date +'%Y-%m-%d')
/usr/bin/gcloud compute instances stop sc-track-job  --zone us-central1-a