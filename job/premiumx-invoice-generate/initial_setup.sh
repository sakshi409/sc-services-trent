#!/bin/bash

sudo su
apt update -y 
apt install apt-transport-https ca-certificates curl software-properties-common -y 
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo apt-key add -
add-apt-repository "deb [arch=amd64] https://download.docker.com/linux/ubuntu bionic stable"
apt update -y
apt-cache policy docker-ce
apt install docker-ce -y
gcloud auth configure-docker gcr.io --quiet

exec "$@"