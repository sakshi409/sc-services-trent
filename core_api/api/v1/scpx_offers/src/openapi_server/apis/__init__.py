import firebase_admin
from firebase_admin import firestore, credentials

cred = credentials.Certificate('service_account/key.json')
app = firebase_admin.initialize_app(cred)