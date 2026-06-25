import os
import firebase_admin
from firebase_admin import credentials, firestore
from flask import Flask, jsonify

app = Flask(__name__)

def get_firestore_db():
    if not firebase_admin._apps:
        cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "scripts/firebase-sdk.json")
        if os.path.exists(cred_path):
            firebase_admin.initialize_app(credentials.Certificate(cred_path))
        else:
            firebase_admin.initialize_app()
    return firestore.client()

def get_stripe_customer_id(customer_uid):
    db = get_firestore_db()
    doc = db.collection("customers-api").document(customer_uid).get()
    customer = doc.to_dict() if doc.exists else None
    
    if not customer:
        return None
    return customer.get("stripe_customer_id") or customer.get("stripeCustomerId") or customer.get("stripeId")

@app.route('/stripe-customer/<user_id>')
def get_stripe_customer(user_id):
    stripe_id = get_stripe_customer_id(user_id)
    if stripe_id:
        return jsonify({"stripe_customer_id": stripe_id})
    return jsonify({"error": "not found"}), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=9000)