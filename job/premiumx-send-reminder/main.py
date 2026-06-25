from datetime import datetime, timedelta
import firebase_admin
from firebase_admin import db, firestore, credentials
import google.cloud.logging
import logging
# import google
import stripe
import google.cloud.secretmanager as secretmanager

STRIPE_KEY = "firestore-stripe-invoices-STRIPE_API_KEY"

admin = firebase_admin.initialize_app()
secretClient =secretmanager.SecretManagerServiceClient()

def getSecret(key):
    PROJECT_ID = admin.project_id
    resourceID = f'projects/{PROJECT_ID}/secrets/{key}/versions/latest'
    version = secretClient.access_secret_version(request={"name":resourceID })
    return version.payload.data.decode("utf-8")


def main():
    STRIPE_SECRET = getSecret(STRIPE_KEY)
    stripe.api_key = STRIPE_SECRET 

    db = firestore.client()
    docs_ref = db.collection("invoices").where("stripeInvoiceStatus", "==", "open").where("reminder_date", "<=", datetime.now())
    docs = docs_ref.get()

    for doc in docs:
        doc_id = doc.id
        data = doc.to_dict()
        stripe_invoice_id = data["stripeInvoiceId"]

        if stripe_invoice_id:
            try:
                stripe.Invoice.send_invoice(stripe_invoice_id,)
                reminder_date = data["reminder_date"]
                if reminder_date:
                    next_reminder_date = reminder_date + timedelta(days=10)
                    try:
                        db.collection("invoices").document(doc_id).update({"reminder_date" : next_reminder_date})
                    except Exception as e:
                        print(f"Error while updating reminder_date in invoice - {e}")
                        logging.error(f"Error while updating reminder_date in invoice - {e}")

            except TypeError as e:
                print("Failed to send invoice, {e}")
                logging.error("Failed to send invoice, {e}")

if __name__ == "__main__":
	# cloud logging
	client = google.cloud.logging.Client()
	client.setup_logging()
	client.logger("premiumx-send-reminder")
	logging.info(f"Started sending reminder at {datetime.now()}")
	main()
	logging.info(f"Finished sending reminder at {datetime.now()}")