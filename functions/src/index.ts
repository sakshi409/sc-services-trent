import * as functions from "firebase-functions";
import axios from "axios";
import { GoogleAuth } from "google-auth-library";
import * as admin from "firebase-admin";
import { DocumentReference } from "@google-cloud/firestore";

import { sendInvoice, updateInvoice } from './firebase-stripe-invoice/src/index';
import { updateInstallment, refundInstallment } from './firebase-installment/index';



// // Start writing Firebase Functions
// // https://firebase.google.com/docs/functions/typescript
//
// export const helloWorld = functions.https.onRequest((request, response) => {
//   functions.logger.info("Hello logs!", {structuredData: true});
//   response.send("Hello from Firebase!");
// });

admin.initializeApp();

// const httpClient = require('httpclient');

exports.sc_services_developer_portal = {
    createApigeeDeveloper: functions.firestore
        .document("customers-api/{customerId}")
        .onCreate(async (snapshot: functions.firestore.QueryDocumentSnapshot, context: functions.EventContext) => {
            const docData: any = snapshot.data();
            const uid = snapshot.id;
            const firstName = "None";
            const lastName = "None";

            let apigeeDeveloperId;
            if (docData.email){
                apigeeDeveloperId = docData.email;
            }
            if (docData.phone){
                apigeeDeveloperId = `${docData.phone}@seatcash.com`;
            }

            const auth = new GoogleAuth({
                scopes: ["https://www.googleapis.com/auth/cloud-platform"],
            });
            const token = await auth.getAccessToken();

            // obtain the current project Id
            const project = await auth.getProjectId();

            const body = {
                email: apigeeDeveloperId, 
                firstName, 
                lastName, 
                userName: uid,
            };
            console.info("request body", JSON.stringify(body));
            const config = {
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
            };
            const url = `https://apigee.googleapis.com/v1/organizations/${project}/developers`;
            await axios.post(url, body, config)
                .catch((err: any) => {
                    console.log(JSON.stringify(err));
                    throw new functions.https.HttpsError("internal", "Failed to create apigee developer");
                });
            try {
                const { customClaims } = await admin.auth().getUser(uid);
                await admin
                    .auth()
                    .setCustomUserClaims(uid, { ...customClaims, apigeeDeveloperId: apigeeDeveloperId });
            } catch (error) {
                console.log(JSON.stringify(error));
                throw new functions.https.HttpsError("internal", "Failed to update custom claims.");
            }

            return;

        }),
    updateApigeeDeveloper: functions.firestore
        .document("customers-api/{customerId}")
        .onUpdate(async (change: functions.Change<FirebaseFirestore.DocumentSnapshot>, context: functions.EventContext) => {
            const docAfter: any = change.after.data();
            const docBefore: any = change.before.data();

            if (!docAfter.apigeeDeveloperId){
                return;
            }

            if (docBefore.name == docAfter.name){
                return;
            }

            const uid = change.after.id;
            const name = docAfter.name.split(" ");
            const firstName = name[0] ? name[0] : "None";
            const lastName = name[1] ? name[1] : "None";

            let apigeeDeveloperId;
            if (docAfter.email){
                apigeeDeveloperId = docAfter.email;
            }
            if (docAfter.phone){
                apigeeDeveloperId = `${docAfter.phone}@seatcash.com`;
            }
            // const userName = email;
            const auth = new GoogleAuth({
                scopes: ["https://www.googleapis.com/auth/cloud-platform"],
            });
            const token = await auth.getAccessToken();

            // obtain the current project Id
            const project = await auth.getProjectId();

            const body = {
                email: apigeeDeveloperId, 
                firstName, 
                lastName, 
                userName: uid,
            };
            console.info("request body", JSON.stringify(body));
            const config = {
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
            };
            const url = `https://apigee.googleapis.com/v1/organizations/${project}/developers/${encodeURIComponent(apigeeDeveloperId)}`;
            await axios.put(url, body, config)
                .catch((err: any) => {
                    console.log(JSON.stringify(err));
                    throw new functions.https.HttpsError("internal", "Failed to update apigee developer");
                });

            return; 

        }),
    
    deleteApigeeDeveloper: functions.firestore
        .document("customers-api/{customerId}")
        .onDelete(async (snapshot: functions.firestore.QueryDocumentSnapshot, context: functions.EventContext) => {
            const docData: any = snapshot.data();

            let apigeeDeveloperId;
            if (docData.email){
                apigeeDeveloperId = docData.email;
            }
            if (docData.phone){
                apigeeDeveloperId = `${docData.phone}@seatcash.com`;
            }
            // const userName = email;
            const auth = new GoogleAuth({
                scopes: ["https://www.googleapis.com/auth/cloud-platform"],
            });
            const token = await auth.getAccessToken();

            // obtain the current project Id
            const project = await auth.getProjectId();

            const config = {
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
            };
            const url = `https://apigee.googleapis.com/v1/organizations/${project}/developers/${encodeURIComponent(apigeeDeveloperId)}`;
            await axios.delete(url, config)
                .catch((err: any) => {
                    console.log(JSON.stringify(err));
                    throw new functions.https.HttpsError("internal", "Failed to delete apigee developer");
                });

            return; 

        }),

    syncStripeToApigee: functions.firestore
        .document("products-api/{productId}/prices/{priceId}")
        .onWrite(async (change: functions.Change<FirebaseFirestore.DocumentSnapshot>, context: functions.EventContext) => {
            const productId = context.params.productId;
            const priceId = context.params.priceId;

            const auth = new GoogleAuth({
                scopes: ["https://www.googleapis.com/auth/cloud-platform"],
            });
            const token = await auth.getAccessToken();

            // obtain the current project Id
            const project = await auth.getProjectId();

            const config = {
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
            };

            try {
                if (!change.after.exists) { //  doc gets deleted
                    console.info("Delete price doc");

                    const price: any = change.before.data();
                    const rateplanName = price.apigee_rateplan;
                    const productName = price.apigee_product;

                    // delete apigee rateplan
                    let url = `https://apigee.googleapis.com/v1/organizations/${project}/apiproducts/${productName}/rateplans/${rateplanName}`;
                    await axios.delete(url, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to delete apigee product rateplan");
                        });

                    // delete apigee product
                    url = `https://apigee.googleapis.com/v1/organizations/${project}/apiproducts/${productName}`;
                    await axios.delete(url, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to delete apigee product");
                        });

                    return;
                }

                let product: any;
                await admin.firestore()
                    .collection("products-api")
                    .doc(productId)
                    .get()
                    .then((doc: any) => {
                        if (doc.exists) {
                            const res = doc.data();
                            product = res;
                        }
                    })
                    .catch((err:any) => {
                        console.error("Error fetching from product doc", err.code);
                    });

                if (!product) {
                    throw new functions.https.HttpsError("failed-precondition", "Something went wrong while fetching data from db");
                }

                const price: any = change.after.data();
                const description: string = price.description;

                const name: string = product.name + " - " + description.split(" ")[0];

                const productBody = {
                    name: name,
                    displayName: name,
                    description: description,
                    approvalType: "auto",
                };

                console.log("productBody", JSON.stringify(productBody));

                const ratePlanBody = {
                    // name: name,
                    apiproduct: name,
                    displayName: name,
                    description: description,
                    billingPeriod: "MONTHLY",
                    currencyCode: "USD",
                    fixedRecurringFee: {
                        currencyCode: "USD",
                        units: "0",
                    },
                    fixedFeeFrequency: 1,
                    consumptionPricingType: "BANDED",
                    consumptionPricingRates: [],
                    state: "PUBLISHED",
                    startTime: new Date().getTime(),
                };

                const consumptionPricingRates: any = [];

                type Tier = {
                    flat_amount: number;
                    flat_amount_decimal: string;
                    unit_amount: number;
                    unit_amount_decimal: string;
                    up_to: number;
                }
                let start = 0;
                price.tiers.forEach((tier: Tier, index: number) => {
                    if (index == 0) {
                        if (tier.flat_amount) {
                            ratePlanBody.fixedRecurringFee.units = (tier.flat_amount / 100).toString();
                        }
                    }

                    const obj = {
                        start: start ? start.toString() : "0",
                        end: tier.up_to ? tier.up_to.toString() : "0",
                        fee: {
                            currencyCode: "USD",
                            nanos: 0,
                            units: 0,
                        },
                    };
                    if (tier.unit_amount_decimal != "0") {
                        if (tier.unit_amount > 100) {
                            const quotient = Math.floor(+tier.unit_amount_decimal / 100);
                            const remainder = +tier.unit_amount_decimal % 100;
                            obj.fee.units = quotient;
                            obj.fee.nanos = remainder * 10000000;
                        }
                        else {
                            obj.fee.nanos = +tier.unit_amount_decimal * 10000000;
                        }
                    }
                    consumptionPricingRates.push(obj);
                    if (tier.up_to) {
                        start = tier.up_to + 1;
                    }
                });

                ratePlanBody.consumptionPricingRates = consumptionPricingRates;
                
                if (!change.before.exists) {// doc gets created
                    console.info("Create price doc");
                    console.log("ratePlanBody", JSON.stringify(ratePlanBody));

                    // create apigee product
                    let url = `https://apigee.googleapis.com/v1/organizations/${project}/apiproducts`;
                    await axios.post(url, productBody, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to create apigee product");
                        });
                    
                    

                    // create apigee rateplan
                    url = `https://apigee.googleapis.com/v1/organizations/${project}/apiproducts/${name}/rateplans`;
                    const ratePlanData = await axios.post(url, ratePlanBody, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to create apigee product rateplan");
                        });

                    await admin.firestore()
                        .collection("products-api")
                        .doc(productId)
                        .collection("prices")
                        .doc(priceId)
                        .update(
                            {
                                apigee_product: name,
                                apigee_rateplan: ratePlanData.data.name,
                            }
                        );
                    return;
                }
                else { // doc gets updated
                    console.info("Update price doc");
                    const price: any = change.before.data();
                    const rateplanName = price.apigee_rateplan;
                    const productName = price.apigee_product;
                    if (!rateplanName || !productName){
                        return;
                    }

                    console.log("ratePlanBody", JSON.stringify(ratePlanBody));

                    // update apigee rateplan
                    const url = `https://apigee.googleapis.com/v1/organizations/${project}/apiproducts/${productName}/rateplans/${rateplanName}`;
                    console.log("url", url);
                    await axios.put(url, ratePlanBody, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to update apigee product rateplan");
                        });
                    return;
                }
            }
            catch (error) {
                console.error(JSON.stringify(error));
                throw new functions.https.HttpsError("internal", "Something went wrong.");
            }
        }),

    apigeeSubscriptionWrite: functions.firestore
        .document("customers-api/{customerId}/subscriptions/{subscriptionId}")
        .onWrite(async (change: functions.Change<FirebaseFirestore.DocumentSnapshot>, context: functions.EventContext) => {
            const customerId = context.params.customerId;
            const subscriptionId = context.params.subscriptionId;

            const auth = new GoogleAuth({
                scopes: ["https://www.googleapis.com/auth/cloud-platform"],
            });
            const token = await auth.getAccessToken();

            // obtain the current project Id
            const project = await auth.getProjectId();

            const config = {
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
            };

            let customer: any;
            await admin.firestore()
                .collection("customers-api")
                .doc(customerId)
                .get()
                .then((doc: any) => {
                    if (doc.exists) {
                        const res = doc.data();
                        customer = res;
                    }
                })
                .catch((err:any) => {
                    console.error("Error fetching from customer doc", err.code);
                });

            let apigeeDeveloperId;
            if (customer.email){
                apigeeDeveloperId = customer.email;
            }
            if (customer.phone){
                apigeeDeveloperId = `${customer.phone}@seatcash.com`;
            }
    

            if (!apigeeDeveloperId){
                throw new functions.https.HttpsError("internal", "Failed to get apigee developer id"); 
            }
            apigeeDeveloperId = encodeURIComponent(apigeeDeveloperId);

            console.info("apigeeDeveloperId", apigeeDeveloperId)
            
            try {
                if (!change.after.exists) {//  doc gets deleted
                    console.info("Delete Subscription")
                    const oldDoc: any = change.before.data(); 

                    //expire apigee subs
                    const subId: string = oldDoc.apigee_sub_id;

                    const url = `https://apigee.googleapis.com/v1/organizations/${project}/developers/${apigeeDeveloperId}/subscriptions/${subId}:expire`;
                    await axios.post(url, {}, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to create apigee product");
                        });
                    return;
                }

                if (!change.before.exists) {// doc gets created
                    console.info("Create Subscription")
                    const newDoc: any = change.after.data(); 
                    const priceRef: DocumentReference = newDoc.price
                    
                    let price: any;
                    await priceRef
                        .get()
                        .then((doc: any) => {
                            if (doc.exists) {
                                const res = doc.data();
                                price = res;
                            }
                        })
                        .catch((err:any) => {
                            console.error("Error fetching from price doc", err.code);
                        });

                    const apigeeProduct: string = price.apigee_product;
                    //create apigee sub
                    const body = {
                        apiproduct: apigeeProduct, 
                    };

                    const url = `https://apigee.googleapis.com/v1/organizations/${project}/developers/${apigeeDeveloperId}/subscriptions`;
                    const resp = await axios.post(url, body, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to create apigee product");
                        });
                    
                    //update sub doc with id
                    await admin.firestore()
                        .collection("customers-api")
                        .doc(customerId)
                        .collection("subscriptions")
                        .doc(subscriptionId)
                        .update(
                            {
                                apigee_sub_id: resp.data.name,
                            }
                        );
                    return;
                }
                else {// doc gets updated
                    console.info("Update Subscription")
                    const oldDoc: any = change.before.data();
                    const newDoc: any = change.after.data();
                    const oldPriceRef: DocumentReference = oldDoc.price;
                    const newPriceRef: DocumentReference = newDoc.price;

                    if (!oldDoc.apigee_sub_id){// hit after just create function
                        return; 
                    }

                    if (oldPriceRef.path == newPriceRef.path && oldDoc.status == "active" && newDoc.status == "active"){
                        console.log("Subscription doc updated without change in subscribed price");
                        return
                    }

                    //expire old sub
                    const subId: string = oldDoc.apigee_sub_id;

                    let url = `https://apigee.googleapis.com/v1/organizations/${project}/developers/${apigeeDeveloperId}/subscriptions/${subId}:expire`;
                    await axios.post(url, {}, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to create apigee product");
                        });

                    if (oldDoc.status == "active" && newDoc.status == "canceled"){
                        // sub changed from active to canceled removed old apigee sub only
                        console.info("subscription changed to cancelled.")
                        return
                    }

                    console.info("Subscription price changed.")
                    
                    //create new sub
                    let price: any;
                    await newPriceRef
                        .get()
                        .then((doc: any) => {
                            if (doc.exists) {
                                const res = doc.data();
                                price = res;
                            }
                        })
                        .catch((err:any) => {
                            console.error("Error fetching from price doc", err.code);
                        });

                    const apigeeProduct: string = price.apigee_product;
                    //create apigee sub
                    const body = {
                        apiproduct: apigeeProduct, 
                    };

                    url = `https://apigee.googleapis.com/v1/organizations/${project}/developers/${apigeeDeveloperId}/subscriptions`;
                    const resp = await axios.post(url, body, config)
                        .catch((err: any) => {
                            console.error(JSON.stringify(err));
                            throw new functions.https.HttpsError("internal", "Failed to create apigee product");
                        });

                    //update sub doc with id
                    await admin.firestore()
                        .collection("customers-api")
                        .doc(customerId)
                        .collection("subscriptions")
                        .doc(subscriptionId)
                        .update(
                            {
                                apigee_sub_id: resp.data.name,
                            }
                        );
                    return;
                }

            }
            catch (error) {
                console.error(JSON.stringify(error));
                throw new functions.https.HttpsError("internal", "Something went wrong.");
            }
        }),
        
    createDeveloper: functions.https.onCall(async (data: any, context: any) => {

        const auth = new GoogleAuth({
            scopes: ["https://www.googleapis.com/auth/cloud-platform"],
        });
        const token = await auth.getAccessToken();
    
        // obtain the current project Id
        const project = await auth.getProjectId();

        const config = {
            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json",
            },
        };            
        const body = {
            email: data.email, 
            firstName: data.firstName, 
            lastName: data.lastName, 
            userName: data.userName,
        };           
        console.info("request body", JSON.stringify(body));
        const url = `https://apigee.googleapis.com/v1/organizations/${project}/developers`;
        await axios.post(url, body, config)
            .catch((err: any) => {
                console.log(JSON.stringify(err));
                throw new functions.https.HttpsError("internal", "Failed to create apigee developer");
            });
        try {
            const { customClaims } = await admin.auth().getUser(data.userName);
            await admin
                .auth()
                .setCustomUserClaims(data.userName, { ...customClaims, apigeeDeveloperId: data.email });
        } catch (error) {
            console.log(JSON.stringify(error));
            throw new functions.https.HttpsError("internal", "Failed to update custom claims.");
        }           
        return;
    }),

    testSync: functions.https.onCall(async (data: any, context: any) => {
        const productId = data.productId;
        const priceId = data.priceId;
        const price: any = data.price;

        const auth = new GoogleAuth({
            scopes: ["https://www.googleapis.com/auth/cloud-platform"],
        });
        const token = await auth.getAccessToken();

        // obtain the current project Id
        const project = await auth.getProjectId();

        const config = {
            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json",
            },
        };

        try {

            let product: any;
            await admin.firestore()
                .collection("products-api")
                .doc(productId)
                .get()
                .then((doc: any) => {
                    if (doc.exists) {
                        const res = doc.data();
                        product = res;
                    }
                })
                .catch((err:any) => {
                    console.error("Error fetching from product doc", err.code);
                });

            if (!product) {
                throw new functions.https.HttpsError("failed-precondition", "Something went wrong while fetching data from db");
            }

            
            const description: string = price.description;

            const name: string = product.name + " - " + description.split(" ")[0];

            const productBody = {
                name: name,
                displayName: name,
                description: description,
                approvalType: "auto",
            };

            console.log("productBody", JSON.stringify(productBody));

            const ratePlanBody = {
                // name: name,
                apiproduct: name,
                displayName: name,
                description: description,
                billingPeriod: "MONTHLY",
                currencyCode: "USD",
                fixedRecurringFee: {
                    currencyCode: "USD",
                    units: "0",
                },
                fixedFeeFrequency: 1,
                consumptionPricingType: "BANDED",
                consumptionPricingRates: [],
                state: "PUBLISHED",
                startTime: new Date().getTime(),
            };

            const consumptionPricingRates: any = [];

            type Tier = {
                flat_amount: number;
                flat_amount_decimal: string;
                unit_amount: number;
                unit_amount_decimal: string;
                up_to: number;
            }
            let start = 0;
            price.tiers.forEach((tier: Tier, index: number) => {
                if (index == 0) {
                    if (tier.flat_amount) {
                        ratePlanBody.fixedRecurringFee.units = (tier.flat_amount / 100).toString();
                    }
                }

                const obj = {
                    start: start ? start.toString() : "0",
                    end: tier.up_to ? tier.up_to.toString() : "0",
                    fee: {
                        currencyCode: "USD",
                        nanos: 0,
                        units: 0,
                    },
                };
                if (tier.unit_amount_decimal != "0") {
                    if (tier.unit_amount > 100) {
                        const quotient = Math.floor(+tier.unit_amount_decimal / 100);
                        const remainder = +tier.unit_amount_decimal % 100;
                        obj.fee.units = quotient;
                        obj.fee.nanos = remainder * 10000000;
                    }
                    else {
                        obj.fee.nanos = +tier.unit_amount_decimal * 10000000;
                    }
                }
                consumptionPricingRates.push(obj);
                if (tier.up_to) {
                    start = tier.up_to + 1;
                }
            });

            ratePlanBody.consumptionPricingRates = consumptionPricingRates;
            

            console.info("Create price doc");
            console.log("ratePlanBody", JSON.stringify(ratePlanBody));

            // create apigee product
            let url = `https://apigee.googleapis.com/v1/organizations/${project}/apiproducts`;
            await axios.post(url, productBody, config)
                .catch((err: any) => {
                    console.error(JSON.stringify(err));
                    throw new functions.https.HttpsError("internal", "Failed to create apigee product");
                });
            
            

            // create apigee rateplan
            url = `https://apigee.googleapis.com/v1/organizations/${project}/apiproducts/${name}/rateplans`;
            const ratePlanData = await axios.post(url, ratePlanBody, config)
                .catch((err: any) => {
                    console.error(JSON.stringify(err));
                    throw new functions.https.HttpsError("internal", "Failed to create apigee product rateplan");
                });

            await admin.firestore()
                .collection("products-api")
                .doc(productId)
                .collection("prices")
                .doc(priceId)
                .update(
                    {
                        apigee_product: name,
                        apigee_rateplan: ratePlanData.data.name,
                    }
                );
            return;
        }
        catch (error) {
            console.error(JSON.stringify(error));
            throw new functions.https.HttpsError("internal", "Something went wrong.");
        }
    }),
};



exports.sc_services_premiumx = {
    updateInstallment: updateInstallment,
    refundInstallment: refundInstallment
}
    


// code from firebase stripe extension
exports.ext_firestore_stripe_invoices = {
    sendInvoice: sendInvoice,
    updateInvoice: updateInvoice
}