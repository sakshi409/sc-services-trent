import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore
import json
import csv
import requests

collection_name = "products-api"

# initializations 
cred = credentials.Certificate('firebase-sdk.json')
app = firebase_admin.initialize_app(cred)

db = firestore.client()
project_id = app.project_id

# fetching products.
collection_ref = db.collection(collection_name).where("active", "==", True)
docs = collection_ref.stream()

print("Script execution started!\n\n")
counter = 0
for doc in docs:
	counter += 1
	doc_id = doc.id
	collection_ref = db.collection(collection_name).document(doc_id).collection("prices")
	price_docs = collection_ref.stream()
	for price_doc in price_docs:
		price_doc_id = price_doc.id
		data = price_doc.to_dict()
		headers = {"Content-Type": "application/json"}
		body = {"data":{"productId": doc_id, "priceId": price_doc_id, "price": data}}
		url = f"https://us-central1-{project_id}.cloudfunctions.net/sc_services_developer_portal-testSync"
		r = requests.post(url,headers=headers, data=json.dumps(body))
		print(f"Product doc {doc_id} with Price doc {price_doc_id} : ",r.status_code)

print("\n\nScript execution Ended!")