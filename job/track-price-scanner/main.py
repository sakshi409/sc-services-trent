from gc import get_threshold
import firebase_admin
# from firebase_admin import credentials
from firebase_admin import firestore
import google.cloud.secretmanager as secretmanager
from datetime import datetime
import requests
import logging
import json
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import *
from twilio.rest import Client
import os
import pytz
from config import destination_dict, origin_dict, airline_dict, generate_template, generate_airline_table, generate_search_table
import google.cloud.logging

client = google.cloud.logging.Client()
client.setup_logging()
client.logger("track_price_scanner")

# initializations 
COUNTRY_CODE = "+1"
# COUNTRY_CODE = "+1"
TWILIO_PHONE_NUMBER = "+15017122661"
infare_endpoint = "http://10.128.0.47/api/v1/scfi"
watchlist_collection_name = "watchlist"
customers_collection_name = "customers"
webhooks_collection_name = "webhooks"

# cred = credentials.Certificate('firebase-sdk.json')
app = firebase_admin.initialize_app()
secretClient =secretmanager.SecretManagerServiceClient()

db = firestore.client()



def getSecret(key):
    PROJECT_ID = app.project_id
    resourceID = f'projects/{PROJECT_ID}/secrets/{key}/versions/latest'
    version = secretClient.access_secret_version(request={"name":resourceID })
    return version.payload.data.decode("utf-8")

def get_change(current, previous):
    if current == previous:
        return 0
    try:
        return (abs(current - previous) / previous) * 100.0
    except ZeroDivisionError:
        return float('inf')

def get_threshold(tiers, value):
    # return 0
    for tier in tiers:
        if value >= tier["start"] and not tier["end"]:
            return tier["value"]
        elif value >= tier["start"] and value <= tier["end"]:
            return tier["value"] 

    return 5

def make_request(path, headers, params):
    try:
        url = infare_endpoint+f"/{path}"
        response = requests.get(url, headers=headers, params=params)
        if response.status_code != 200:
            logging.error(json.dumps(response.text))
            return None
        response = response.json()
        return response
    except Exception as err:
        logging.error(json.dumps(err))
        return None

def send_notification(customer, notification_data):
    logging.info("sending notification...")
    message = "There’s been a price change on the following destinations and dates:\n\n"
    email_template = ""  
    # email_template = "<p>Hello from Seatcash!</p>\n<p>There’s been a price change on the following destinations and dates:</p>"
    api_watchlists = []
    app_watchlists = [] 
    # email_template += "<ul>"
    for search_dict in notification_data: 
        if search_dict["type"] == "APP":
            app_watchlists.append({"items": search_dict["items"], "search": search_dict["search"]})
        else:
            api_watchlists.append({"items": search_dict["items"], "search": search_dict["search"]}) 

        origin = origin_dict[search_dict['search']['origin']]
        destination = destination_dict[search_dict['search']['destination']]
        departureDate = search_dict['search']['departureDate'].date()
        message += f"{origin} to {destination} on {departureDate}\n"
        
        travel_location = f"{origin} to {destination}"
        date_to = search_dict['search']['departureDate'].date().strftime('%a, %b %d')
        date_from = search_dict['search']['returnedDate'].date().strftime('%a, %b %d') if "returnedDate" in search_dict['search'] else None 
        travel_dates = f"{date_to} - {date_from}" if date_from else date_to
        trip_type = f"Round Trip" if "returnedDate" in search_dict['search'] else f"Oneway Trip"
        
        # if len(search_dict["items"]) == 1 and search_dict["items"][0]["aggregate"] == "market":
        #     email_template += generate_search_table(travel_location, travel_dates, trip_type, search_dict['search']["aggregate"], f'${search_dict["items"][0]["oldPrice"]:.2f}', f'${search_dict["items"][0]["updatedPrice"]:.2f}' )
        # else:
        #     email_template += generate_search_table(travel_location, travel_dates, trip_type, search_dict['search']["aggregate"] )
            
        for idx, item in enumerate(search_dict["items"]):
            if idx == 0:
                email_template += generate_search_table(travel_location, travel_dates, trip_type, item )
        
            if item["aggregate"] == "market":
                message +="Overall "
                # email_template += f"Overall "
            else:
                message += f"{airline_dict[item['airline']]} flight "
                email_template += generate_airline_table(f"{airline_dict[item['airline']].title()}", item)
                # email_template += f"{airline_dict[item['airline']]} flight "

            if item["priceChanged"] and item["scoreChanged"]:
                message += f"price changed from {item['oldPrice']:.2f} to {item['updatedPrice']:.2f}, and score changed from {item['oldScore']} to {item['updatedScore']}."

            elif item["priceChanged"]:
                message += f"price changed from {item['oldPrice']:.2f} to {item['updatedPrice']:.2f}." 

            elif item["scoreChanged"]:
                message += f"score changed from {item['oldScore']} to {item['updatedScore']}."
                # email_template += f"score changed from {item['oldScore']} to {item['updatedScore']}."

            message +="\n"
            # email_template += '</li>'
        message +="\n"
        email_template += "<br>"
    message +="\n"
    # email_template += "<br>"
    email_template = generate_template(email_template)
    if len(app_watchlists):

        if "email" in customer:
            sendgrid = Mail()
            sendgrid.to = [
                To(
                    email=customer["email"],
                    name=customer["name"] if "name" in customer else "SeatCash User",
                    p=0
                )
            ]
            sendgrid.from_email = From(
                email=os.environ.get("INVITE_COMMUNICATION_EMAIL"),
                name="SeatCash Team",
                p=1
            )
            sendgrid.reply_to = ReplyTo(
                email=os.environ.get("INVITE_COMMUNICATION_EMAIL"),
                name="SeatCash Team"
            )

            sendgrid.subject = Subject("Tracked flights update")

            sendgrid.content = [
                Content(
                    mime_type="text/html",
                    content=email_template
                )
            ]
            sendgrid_client = SendGridAPIClient(os.environ.get("SENDGRID_API"))
            try:
                            
                response = sendgrid_client.send(sendgrid)
            except Exception as err:
                logging.error(f"error in sending email to {customer['email']}, error: {str(err)}")
            
        if "phone_number" in customer:
            account_sid = os.environ.get("TWILIO_SSID")
            auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
            client = Client(account_sid, auth_token)

            try:
                message = client.messages \
                            .create(
                                body=message,
                                from_=TWILIO_PHONE_NUMBER,
                                to=COUNTRY_CODE+"-"+customer["phone_number"]
                            )
            except Exception as err:
                logging.error(f"error in sending phone to {customer['email']}, error: {str(err)}")

                

    # type API, user user_id to get webhooks doc > webhookURL, headers
    if len(api_watchlists):
        webhook_collection_ref = db.collection(webhooks_collection_name).where("userId", "==", customer["id"]).where("APIName", "==", "Track")
        webhook_docs = webhook_collection_ref.stream()
        for webhook_doc in webhook_docs:
            webhook_doc_id = webhook_doc.id
            webhook = webhook_doc.to_dict()
            webhookURL = webhook["webhookURL"]
            webhookHeaderList = webhook["headers"]
            webhookHeaders = {}
            for header in webhookHeaderList:
                webhookHeaders[header["key"]] = header["value"]
            try:
                webhook_response = requests.post(webhookURL, headers=webhookHeaders, data=json.dumps(api_watchlists, default=str))
            except Exception as err:
                logging.error(f"error in sending to webhook to {customer['email']}, error: {str(err)}")
                





def fetch_data(watchlist, tiers):
    logging.info("Fetching data...")
    data_dict = {}

    params = {}
    headers = {
        "user-id": watchlist["userId"]
    }

    url = f'price/{watchlist["search"]["searchId"]}'

    old_price_response = make_request(url, headers, params)
    if not old_price_response:
        return 

    # Fetch price and score with search id and reCalculate
    new_params = params
    new_params["reCalculate"]= True

    new_price_response = make_request(url, headers, new_params)
    if not new_price_response:
        return

    if not (len(old_price_response["items"]) and len(new_price_response["items"])):
        return

    for item in old_price_response["items"]:
        key = f'{item["aggregate"]}_{item["airline"]}_{item["searchClass"]}_{item["currency"]}'
        if key not in data_dict:
            data_dict[key] = {}
        if watchlist["search"]["aggregate"] == "market":
            data_dict[key]['oldPrice'] = item["low"]
        else:
            if item["airline"] in watchlist["search"]["airline"] and item["searchClass"] in watchlist["search"]["searchClass"]:
                data_dict[key]['oldPrice'] = item["low"]

    for item in new_price_response["items"]:
        key = f'{item["aggregate"]}_{item["airline"]}_{item["searchClass"]}_{item["currency"]}'
        if watchlist["search"]["aggregate"] == "market":
            data_dict[key]['updatedPrice'] = item["low"]
        else:
            if item["airline"] in  watchlist["search"]["airline"] and item["searchClass"] in watchlist["search"]["searchClass"]:
                data_dict[key]['updatedPrice'] = item["low"]


    url = f'score/{watchlist["search"]["searchId"]}'
    old_score_response = make_request(url, headers, params)
    if not old_score_response:
        return

    new_score_response = make_request(url, headers, new_params)
    if not new_score_response:
        return

    if not (len(old_score_response["items"]) and len(new_score_response["items"])):
        return

    for item in old_score_response["items"]:
        key = f'{item["aggregate"]}_{item["airline"]}_{item["searchClass"]}_{item["currency"]}'
        if key not in data_dict:
            data_dict[key] = {}
        if watchlist["search"]["aggregate"] == "market":
            data_dict[key]['oldScore'] = item["score"]
        else:
            if item["airline"] in watchlist["search"]["airline"] and item["searchClass"] in watchlist["search"]["searchClass"]:
                data_dict[key]['oldScore'] = item["score"]

    for item in new_score_response["items"]:
        key = f'{item["aggregate"]}_{item["airline"]}_{item["searchClass"]}_{item["currency"]}'
        if key not in data_dict:
            data_dict[key] = {}
        if watchlist["search"]["aggregate"] == "market":
            data_dict[key]['updatedScore'] = item["score"]
        else:
            if item["airline"] in watchlist["search"]["airline"] and item["searchClass"] in watchlist["search"]["searchClass"]:
                data_dict[key]['updatedScore'] = item["score"]

    data = []
    for key, value in data_dict.items():
        if not value:
            continue
        change_pct = get_change(value["updatedPrice"], value["oldPrice"]) 
        # if change_pct > get_threshold(tiers, v):
        aggregate, airline, searchClass, currency = key.split("_") 
        item = {
            "aggregate": aggregate,
            "airline": airline if airline and airline != "None" else None,
            "searchClass": searchClass,
            "currency": currency,
            "oldPrice": None,
            "updatedPrice": None,
            "oldScore": None,
            "updatedScore": None,
            "priceChanged": False,
            "scoreChanged": False
        }
        threshold = get_threshold(tiers, value["oldPrice"])
        if change_pct >= threshold:
            item['oldPrice'] = value['oldPrice']
            item['updatedPrice'] = value['updatedPrice']
            item['priceChanged'] = True
        else:
            logging.info(f"current percentage: {change_pct}, threshold: {threshold} for key {key}") 

        if ('oldScore' in value) and (value['oldScore'] != value['updatedScore']):
        # if value['oldScore'] == value['oldScore']:
            item['oldScore'] = value['oldScore']  
            item['updatedScore'] = value['updatedScore']  
            item['scoreChanged'] = True 

        if item['priceChanged'] or item['scoreChanged']:
            data.append(item)

    if not len(data):
        return 

    webhook_payload = {
        "items": data,
        "search": watchlist["search"],
        "type": watchlist["type"]
    }
    return webhook_payload


def main(docs):
    logging.info("Stated main.py...")
    print("Started main.py")
    tiers = json.loads(getSecret("WATCHLIST_THRESHOLD_TIERS"))
    # tiers = []
    os.environ['SENDGRID_API'] = getSecret('SENDGRID_API') 
    os.environ['INVITE_COMMUNICATION_EMAIL'] = getSecret('INVITE_COMMUNICATION_EMAIL') 
    os.environ['TWILIO_SSID'] = getSecret('TWILIO_SSID') 
    os.environ['TWILIO_AUTH_TOKEN'] = getSecret('TWILIO_AUTH_TOKEN') 

    user_watchlist = {}
    for doc in docs:
        doc_id = doc.id
        watchlist = doc.to_dict()
        
        if doc_id:
            # Mark archived if expired
            if "search" in watchlist and "departureDate" in watchlist["search"]:
                
                departureDate = watchlist["search"]["departureDate"]
                if isinstance(departureDate, str):
                    departureDate = datetime.strptime(departureDate,"%Y-%m-%d").replace(tzinfo=pytz.utc)
                # watchlist["search"]["departureDate"] = departureDate.date()

                currentDate = datetime.utcnow().replace(tzinfo=pytz.utc)
                if departureDate < currentDate:
                    logging.info(f"Marking watchlist {doc_id} 'archived'.")
                    db.collection(watchlist_collection_name).document(doc_id).update({
                        'status': "archived"
                    })
                elif "searchId" in watchlist["search"]:
                    if watchlist["userId"] not in user_watchlist:
                        user_watchlist[watchlist["userId"]] = []
                    user_watchlist[watchlist["userId"]].append(watchlist)
                else:
                    logging.info(f"Marking watchlist {doc_id} 'archived'.")
                    db.collection(watchlist_collection_name).document(doc_id).update({
                        'status': "archived"
                    })

    for user_id, watchlists in user_watchlist.items():
        notification_data = []
        try:
            for watchlist in watchlists:
                data = fetch_data(watchlist, tiers)
                if data:
                    notification_data.append(data)
            else:
                if len(notification_data):
                    customer_doc = db.collection(customers_collection_name).document(user_id).get()
                    if customer_doc.exists:
                        customer = customer_doc.to_dict()
                        customer["id"] = customer_doc.id
                        send_notification(customer, notification_data)
        except Exception as e:
            logging.error(f"Error in watchlist of user {user_id} - {e}") 





if __name__ == "__main__":
    # Fetch tracked prices - firestore active watchlist
    collection_ref = db.collection(watchlist_collection_name).where("status", "==", "active")
    docs = collection_ref.stream()
    print("started price scanner job")
    logging.info("Fetching watchlist docs...")
    main(docs)
