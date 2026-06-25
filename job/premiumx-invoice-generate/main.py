import logging
import google.cloud.logging
import os
import firebase_admin
from firebase_admin import db, firestore, credentials
from firebase_admin import exceptions 
from datetime import datetime, timedelta
from model import Installment, CreateInvoiceDoc


invoice_frequency = 30


def main():
	firebase_admin.initialize_app()
	db = firestore.client()
	docs = db.collection("installments").where("status", "==", "active").where("next_invoice_date","<=", datetime.now()).get()

	for doc in docs:
		doc_id = doc.id
		logging.info(f"starting for installment id: {doc_id}")
		print(doc_id)
		data = doc.to_dict()
		try:
			validated = Installment(**data)
			data = validated.dict()
		except (ValueError, TypeError) as e:
			logging.error(f"Installment doc validation failed, {e}")	
			print("e",e)
			continue
		if doc_id:
			# create a invoice doc
			items = [{	"amount": data["amount_per_installment"], 
					"quantity": 1,
					"currency": data["currency"].lower() if "currency" in data and data["currency"] else "usd", 
					"description": data["description"] if "description" in data and data["description"] else None 
				}]
			invoice_obj = CreateInvoiceDoc(data['customer_id'], data['stripe_customer_id'], doc_id, data['offer_id'], items, data['payment_method_id'], data['card'])
			invoice_doc = vars(invoice_obj)
			try:
				db.collection("invoices").add(invoice_doc)
			except Exception as e:
				logging.error(f"Error while creating invoice document - {e}")
				print(f"Error while creating invoice document - {e}")
				continue

			
			updated_fields = {
				"next_invoice_date": None,
				"invoices_generated": data['invoices_generated'] + 1,
				"last_invoice_generated_at": datetime.now(),
				"updated_at": datetime.now()
			}
			if data['invoices_generated'] + 1 != data['total_installments']:
				updated_fields['next_invoice_date'] = data['next_invoice_date'] + timedelta(days=invoice_frequency) 
			
			try:
				db.collection("installments").document(doc_id).update(updated_fields)
			except Exception as e:
				logging.error(f"Error while updating Invoice document - {e}")
				print(f"error while updating installment document - {e}")

if __name__ == "__main__":
	# cloud logging
	client = google.cloud.logging.Client()
	client.setup_logging()
	client.logger("premiux-invoice-generate")
	logging.info(f"Starting invoice generation at {datetime.now()}")
	main()
	logging.info(f"Finished invoice generation at {datetime.now()}")