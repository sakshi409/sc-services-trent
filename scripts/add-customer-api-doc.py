import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime

# initializations 
cred = credentials.Certificate('firebase-sdk.json')
firebase_admin.initialize_app(cred)
db = firestore.client()

# fetch customer from customer-portal.
collection_ref = db.collection("customers")
cp_docs = collection_ref.stream()

print("Script execution started!")
counter = 0
for doc in cp_docs:
	doc_id = doc.id
	data = doc.to_dict()

	ref = db.collection("customers-api").document(doc_id).get()

	if not ref.exists: # if not exists then create doc
		counter += 1
		db.collection("customers-api").document(doc_id).set(data)
		print(f"\rDocs updated - {counter}", end="")

print("\nScript execution completed!")