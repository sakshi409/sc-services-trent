from pydantic import BaseModel, validator, parse_obj_as
from typing import Optional, List, Union
from datetime import datetime, timedelta
from firebase_admin import firestore

class Card(BaseModel):
	payment_method_id: str
	last4: str
	exp_month: str
	exp_year: str
	platform: str = "stripe"
	funding: str
	brand: str

class Installment(BaseModel):
	customer_id: str
	stripe_customer_id: str
	created_at: datetime
	updated_at: datetime
	total_amount: int
	total_amount_collected: int
	amount_per_installment: int
	total_installments: int
	invoices_generated: int
	invoices_paid: int
	status: str
	last_invoice_generated_at: Optional[datetime]
	last_invoice_paid_at: Optional[datetime]
	offer_id: str
	next_invoice_date: Optional[datetime]
	currency: Optional[str]
	description: Optional[str]
	payment_method_id: str
	card: Optional[Card]


class CreateInvoiceDoc(object):
  def __init__(self, customer_id, stripe_customer_id, installment_id, offer_id, items, payment_method_id, card):
    self.created_at = firestore.SERVER_TIMESTAMP
    self.customer_id = customer_id
    self.stripe_customer_id = stripe_customer_id
    self.installment_id = installment_id
    self.offer_id = offer_id
    self.items = items
    self.stripeInvoiceStatus = "draft"
    self.payment_method_id = payment_method_id
    self.due_date = datetime.now() + timedelta(days=30)
    self.reminder_date = datetime.now() + timedelta(days=30 + 10)
    self.card = card