# Steps to run ncl job.

## 1. Open Google Cloud console [https://console.cloud.google.com/]
## 2. Select project "seatcash-qa" from dropdown.
## 3. Go to cloud storage by searching or by url [https://console.cloud.google.com/storage/browser?project=seatcash-qa].
## 4. Go to "ncl_input_qa" bucket & navigate to input directory. [https://console.cloud.google.com/storage/browser/ncl_input_qa/input?project=seatcash-qa]
## 5. Create a folder with date as name. eg: 2022-12-31
## 6. Upload the File with ncl input schema.
## 7. Go to Compute engine by searching or by url [https://console.cloud.google.com/compute/instances?project=seatcash-qa]
## 8. Start the vm "sc-ops-ncl" vm by clickin on more actions button and then start/resume.
## 9. Observe the "ncl-job-qa" slack channel for alerts.
## 10. Once job is complete. Navigate to output directory in cloud storage. [https://console.cloud.google.com/storage/browser/ncl_input_qa/output?project=seatcash-qa]