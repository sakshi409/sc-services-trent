import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore
import json
import requests

collection_name = "customers-api"

# initializations 
cred = credentials.Certificate('scripts/firebase-sdk.json')
firebase_admin.initialize_app(cred)

db = firestore.client()
project_id = "SC-PrimaryWorkspace"

# fetching products.
collection_ref = db.collection(collection_name)
docs = collection_ref.stream()


for doc in docs:
	firstname = "None"
	lastname = "None"
	doc_id = doc.id
	collection_ref = db.collection(collection_name).document(doc_id)
	customer_docs = collection_ref.get()
	data = customer_docs.to_dict()	
	try:
		name = data["name"].split()
		if len(name) > 0:
			firstname = name[0]

			if len(name) > 1:	
				lastname = name[1]
	except:
		firstname = "None"
		lastname = "None"

	headers = {"Content-Type": "application/json"}
	body = {"data":{"email": data["email"], "firstName": firstname, "lastName": lastname, "userName": doc_id}}
	url = f"https://us-central1-{project_id}.cloudfunctions.net/sc_services_developer_portal-createDeveloper"
	r = requests.post(url,headers=headers, data=json.dumps(body))

print("\n\nScript execution Ended!")