
from pydantic import BaseModel, validator, parse_obj_as
from typing import Optional, List, Union
from datetime import datetime, timedelta
from firebase_admin import firestore
import firebase_admin

firebase_admin.initialize_app()
db = firestore.client()
class Installment(BaseModel):
	customer_id: str = "wIUR4bYLeTQQFjtjlleSJfETL323"
	stripe_customer_id: str = "cus_Nj0pq6rY3LURdm"
	created_at: datetime = datetime.now()
	updated_at: datetime = datetime.now()
	total_amount: int = 40000
	total_amount_collected: int = 0
	amount_per_installment: int = 5000
	total_installments: int = 8
	invoices_generated: int = 0
	invoices_paid: int = 0
	status: str = "active"
	last_invoice_generated_at: Optional[datetime] = None 
	last_invoice_paid_at: Optional[datetime]  = None 
	offer_id: str = "test"
	next_invoice_date: Optional[datetime] = datetime.now() + timedelta(days=1)
	currency: Optional[str]= "usd"
	description: Optional[str] = "first installment"


data = Installment()
print(data.dict())
db.collection("installments").add(data.dict())