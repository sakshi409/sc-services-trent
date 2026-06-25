/*
 * Copyright 2020 Stripe, Inc.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *    https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import * as admin from 'firebase-admin';
import * as functions from 'firebase-functions';
import Stripe from 'stripe';

const stripe = new Stripe(process.env.STRIPE_API_KEY!, {
    apiVersion: '2020-03-02',
    appInfo: {
      name: 'Firebase STRIPE_SECRET',
      version: '0.2.1',
    },
  });

export const updateInstallment = functions.firestore.document("invoices/{invoiceId}")
  .onWrite(async (change: functions.Change<FirebaseFirestore.DocumentSnapshot>, context: functions.EventContext) => {
    const docAfter: any = change.after.data();
    const docBefore: any = change.before.data();

    try {
        if (!change.after.exists) { //  doc gets deleted
            console.log("delete invoices code called")
        }

        else if (!change.before.exists) {// doc gets created
            console.log("create invoices code called")
        }

        else { // doc gets updated
            console.log("update invoices code called")
            let installment_id: any;

            if (docAfter.stripeInvoiceStatus === 'paid' && docBefore.stripeInvoiceStatus != 'paid'){
                installment_id = docAfter.installment_id
            }
            if (installment_id) {
                const installmentsRef = admin.firestore().collection("installments").doc(installment_id);
                installmentsRef.get()
                .then((installmentDoc: any) => {
                    if (installmentDoc.exists) {
                        try {
                            if (installmentDoc.get("total_installments") === installmentDoc.get("invoices_paid") + 1) {
                                installmentsRef.update({
                                    status: "completed",
                                    total_amount_collected: admin.firestore.FieldValue.increment(installmentDoc.get("amount_per_installment")),
                                    invoices_paid: admin.firestore.FieldValue.increment(1),
                                    last_invoice_paid_at: new Date()
                                });
                            }
                            else if (installmentDoc.get("total_installments") > installmentDoc.get("invoices_paid")) {
                                installmentsRef.update({
                                    total_amount_collected: admin.firestore.FieldValue.increment(installmentDoc.get("amount_per_installment")),
                                    invoices_paid: admin.firestore.FieldValue.increment(1),
                                    last_invoice_paid_at: new Date()
                                    });
                            }
                        }
                        catch (error) {
                            console.error(JSON.stringify(error));
                            throw new functions.https.HttpsError("internal", "Something went wrong.");
                        }
                    }
                });
            }
        }
    }
    catch (error) {
        console.error(JSON.stringify(error));
        throw new functions.https.HttpsError("internal", "Something went wrong.");
    }
  }
);


export const refundInstallment = functions.firestore.document("installments/{installmentId}")
  .onWrite(async (change: functions.Change<FirebaseFirestore.DocumentSnapshot>, context: functions.EventContext) => {
    const docAfter: any = change.after.data();
    const docBefore: any = change.before.data();
    const installment_id = context.params.installmentId;

    try {
        if (!change.after.exists) { //  doc gets deleted
            console.log("delete invoice refund code called")
        }

        else if (!change.before.exists) {// doc gets created
            console.log("create invoice refund code called")
        }

        else { // doc gets updated
            console.log("update invoice refund code called")
            let stripe_customer_id: any;
            

            if (docAfter.status === 'cancelled' && docBefore.status != 'cancelled'){
                stripe_customer_id = docAfter.stripe_customer_id
                const invoiceRef = admin.firestore().collection("invoices").where("stripe_customer_id", "==" , stripe_customer_id).where("installment_id", "==", installment_id);
                invoiceRef.get()
                .then((invoiceDoc: any) =>{
                    invoiceDoc.forEach(async (doc: any) => {
                        const stripe_invoice_id = doc.get("stripeInvoiceId")
                    
                        try{
                            
                            if (doc.get("stripeInvoiceStatus") === "paid") {
                                const refund_amount = docAfter.amount_per_installment;

                                if (docAfter.refund_method === "stripe_balance"){
                                    await stripe.customers.createBalanceTransaction(
                                        stripe_customer_id,
                                        {
                                            amount: -refund_amount,
                                            currency: 'usd',
                                        }
                                    );
                                }
                                
                                if (docAfter.refund_method === "original_payment_method"){
                                    const invoice = await stripe.invoices.retrieve(stripe_invoice_id, );
                                    await stripe.refunds.create(
                                        {
                                            charge: invoice.charge as string,
                                        }
                                    );
                                }
                            }
                        }
                        catch (error) {
                            console.error(JSON.stringify(error));
                            throw new functions.https.HttpsError("internal", "Something went wrong.");
                        }
                    })
                });
            }
        }
    }
    catch (error) {
        console.error(JSON.stringify(error));
        throw new functions.https.HttpsError("internal", "Something went wrong.");
    }
  }
);