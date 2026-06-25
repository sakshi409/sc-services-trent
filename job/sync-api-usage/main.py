from google.oauth2 import service_account
import json
import requests
import firebase_admin
from firebase_admin import firestore,credentials
import google.cloud.secretmanager as secretmanager
import stripe
from datetime import datetime, date, timedelta
import pytz
import logging
import argparse
import google.auth
import google.cloud.logging

client = google.cloud.logging.Client()
client.setup_logging()
client.logger("sync-api-usage")
scopes=["https://www.googleapis.com/auth/cloud-platform"]
STRIPE_KEY = "firestore-stripe-payments-dev-portal-STRIPE_API_KEY"

# cred = credentials.Certificate('key.json')
admin = firebase_admin.initialize_app()
secretClient =secretmanager.SecretManagerServiceClient()

def getSecret(key):
    PROJECT_ID = admin.project_id
    resourceID = f'projects/{PROJECT_ID}/secrets/{key}/versions/latest'
    version = secretClient.access_secret_version(request={"name":resourceID })
    return version.payload.data.decode("utf-8")

def get_start_and_end(date):
    
    date = datetime.strptime(date, "%Y-%m-%d").astimezone(pytz.timezone("UTC"))
    start = date.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(1)
    end = start.replace(hour=23, minute=59, second=59, microsecond=999)

    return start, end

def syncAPIUsage():
    logging.info(f"Sync Apigee Usage started for date {prev_date}")

    STRIPE_SECRET = getSecret(STRIPE_KEY)
    format = '%m/%d/%Y %H:%M:%S'
    stripe.api_key = STRIPE_SECRET 

    startOfDay, endOfDay = get_start_and_end(prev_date)
    startDate = startOfDay.strftime(format)
    endDate = endOfDay.strftime(format) 


    # auth = service_account.Credentials.from_service_account_file(
    #    'key.json',
    #    scopes = ["https://www.googleapis.com/auth/cloud-platform"],
    # )
    credentials, project = google.auth.default(scopes=scopes)
    
    try:
        if not credentials.valid:
            auth_req = google.auth.transport.requests.Request()
            credentials.refresh(auth_req)
    except Exception as e:
        logging.info(f"Error while getting google creds {e}")
        return

    config = {
    "headers": {
        "Authorization": f"Bearer {credentials.token}",
        "Content-Type": "application/json",
    },
    "params":{
        "filter": None,
        "select": "sum(message_count)",
        "timeRange": f"{startDate}~{endDate}"
    }
    }

    db = firestore.client()
    customer_ref = db.collection(u'customers-api').order_by('apigeeDeveloperId')
    customerSnapshot = customer_ref.get()

    if not customerSnapshot:
        logging.error('No customer doc found in collection.')
        return {'status': 'success', 'data': {'message': 'No records found'}, 'code': 200}

    for customerDoc in customerSnapshot:
        customerUID = customerDoc.id
        customerApigeeId = customerDoc.to_dict()['apigeeDeveloperId']

        # subscriptions that are active
        active_sub_ref = db.collection(u'customers-api').document(customerUID).collection(u'subscriptions').where(u'status', u'==', u'active')
        activesubSnapshot = active_sub_ref.get()

        if not activesubSnapshot:
            logging.info(f'No subscriptions that are active found for customer {customerApigeeId}')
            continue
        else:
            for subscriptionDoc in activesubSnapshot:
                subscription = {
                    'id': subscriptionDoc.id,
                    **subscriptionDoc.to_dict(),
                }

                try:
                    update_stripe_usage(project, stripe, customerApigeeId, subscription, config)
                except Exception as error:
                    logging.error(json.dumps(error))
                    # raise Exception('Something went wrong.')

        # subscriptions that are cancelled today
        sub_snapshot_ref = db.collection("customers-api").document(customerUID).collection("subscriptions").where("ended_at", ">=",startOfDay).where("ended_at", "<=", endOfDay)
        sub_snapshot = sub_snapshot_ref.get()
        
        if not sub_snapshot:
            logging.info(f"No subscriptions that are cancelled today found for customer {customerApigeeId}")
            continue
        else:
            for subscription_doc in sub_snapshot.documents: # recheck
                subscription = {
                    "id": subscription_doc.id,
                    **subscription_doc.to_dict(),
                }
                try:
                    update_stripe_usage(project, stripe, customerApigeeId, subscription, config)
                except Exception as error:
                    logging.error(json.dumps(error))
                    # raise Exception('Something went wrong.')
    return

                    

def update_stripe_usage(project, stripe, customer_apigee_id, subscription, config):
    environment = "eval"

    # fetch price doc
    price = None
    try:
        doc = subscription["price"].get()
        if doc.exists:
            price = doc.to_dict()
    except Exception as err:
        logging.error(f"Error fetching from price doc {json.dumps(err)}")
        raise Exception("Failed to fetch price doc")

    config["params"]["filter"] = f"(api_product eq '{price['apigee_product']}') and (developer_email eq '{customer_apigee_id}')"

    url = f"https://apigee.googleapis.com/v1/organizations/{project}/environments/{environment}/stats/api_product,developer_email"
    try:
        resp = requests.get(url, headers=config["headers"], params= config["params"])
    except Exception as err:
        logging.error(json.dumps(err))
        raise Exception("Failed to create apigee product")

    if resp.status_code != 200:
        logging.error(f"Received {resp.status_code} from apigee stats api.")
        return

    received_resp = resp.json()["environments"][0]

    if "dimensions" in received_resp and len(received_resp["dimensions"]):
        dimension = received_resp["dimensions"][0]
        if dimension["name"] != f"{price['apigee_product']},{customer_apigee_id}":
            logging.error(f"something wrong with apigee stats api Resp, {json.dumps(received_resp)}")
            return

        if dimension["metrics"][0]["name"] != "sum(message_count)":
            logging.error(f"something wrong with apigee stats api Resp, {json.dumps(received_resp)}")
            return

        count_str = dimension["metrics"][0]["values"][0]

        if not count_str:
            logging.error(f"something wrong with apigee stats api Resp, {json.dumps(received_resp)}")
            return


        try:
            result = stripe.SubscriptionItem.create_usage_record(subscription["items"][0]["id"], quantity=int(count_str))
            logging.info(f"updated usage for customer {customer_apigee_id} - product {price['apigee_product']}")
            return result
        except Exception as err:
            logging.error(f"something wrong while adding usage to stripe, {json.dumps(err)}")
            return
    else:
        logging.info(f'No usage return by apigee for customer {customer_apigee_id} - product {price["apigee_product"]}')
        return

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('prev_date', default=date.today())
    args = parser.parse_args()
    prev_date = args.prev_date
    syncAPIUsage()