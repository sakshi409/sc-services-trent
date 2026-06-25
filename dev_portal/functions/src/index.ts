import * as functions from "firebase-functions";
import * as admin from "firebase-admin";
import * as twilio from "twilio";
import {SecretManagerServiceClient} from "@google-cloud/secret-manager";
// import * as sgMail from '@sendgrid/mail';


/**
 * Global const - START
 */
const secretClient = new SecretManagerServiceClient();
admin.initializeApp();

/**
 * Global const - END
 */

/**
 * Utility functions - START
 */

/**
 *
 * @param {string} key Secret key to be fetched
 * @return {string} Secret value to the given key
 */
async function getSecret(key: string): Promise<any> {
  const PROJECT_ID = admin.instanceId().app.options.projectId;
  const resourceID = `projects/${PROJECT_ID}/secrets/${key}/versions/latest`;
  const [version] = <any> await secretClient.accessSecretVersion({
    name: resourceID,
  });
  return version.payload.data.toString();
}


/**
 * Utility functions - END
 */

/**
 * Cloud functions - START
 */

// send Email OTP to the given email
exports.sendEmailOTP = functions.https.onCall(async (data: any, context: any) => {
  const accountSid = await getSecret("TWILIO_SSID");
  const authToken = await getSecret("TWILIO_AUTH_TOKEN");
  const serviceID = await getSecret("TWILIO_SERVICE_ID");
  const client = twilio(accountSid, authToken);

  const email = data.payload.email;

  return client.verify.v2.services(serviceID)
      .verifications
      .create({to: email, channel: "email"})
      .then((verification:any) => {
        console.log(`send email OTP response => ${JSON.stringify(verification)}`);
        return {status: "success", code: 200, data: verification.status};
      })
      .catch((error:any) => {
        return {status: "error", code: error.code, data: error.message};
      });
});

// verify the given Email OTP against the email
exports.verifyEmailOTP = functions.https.onCall(async (data: any, context: any) => {
  const accountSid = await getSecret("TWILIO_SSID");
  const authToken = await getSecret("TWILIO_AUTH_TOKEN");
  const serviceID = await getSecret("TWILIO_SERVICE_ID");
  const client = twilio(accountSid, authToken);

  const email = data.payload.email;
  const otp = data.payload.otp;

  return client.verify.v2.services(serviceID)
      .verificationChecks
      .create({to: email, code: otp})
      .then((verificationCheck:any) => {
        console.log(`verify email OTP response => ${JSON.stringify(verificationCheck)}`);
        return {status: "success", code: 200, data: verificationCheck.status};
      })
      .catch((error:any) => {
        return {status: "error", code: error.code, data: error.message};
      });
});


// export const sendWelcomeEmail = functions.firestore
//     .document('customers/{customerId}')
//     .onCreate(async (snapshot: functions.firestore.QueryDocumentSnapshot, context: functions.EventContext) => {
//         const customer_id: string = snapshot.id;

//         if (!customer_id) {
//             console.error(`Something went wrong, got null customer id`)
//             return
//         }
//         const data = snapshot.data()

//         if (!data) {
//             console.error(`Something went wrong, got null value in customer doc data`)
//             return
//         }

//         const template_id = 'd-e28c98f0fb124a3ba97b40c2e73b0c67';
//         const from_email = await getSecret('INVITE_COMMUNICATION_EMAIL');

//         const customer_email = data.email
//         const customer_name = data.name
//         // const phone_number = data.phone_number

//         const subject = "Welcome to SeatCash";

//         const emailTemplate: sgMail.MailDataRequired = {
//           to: customer_email,
//           from: from_email,
//           templateId: template_id,
//           dynamicTemplateData: {
//               subject: subject,
//               first_name: customer_name,
//           }
//       }

//       const EMAILAPIKEY = await getSecret('SENDGRID_API');
//       sgMail.setApiKey(EMAILAPIKEY)
//         sgMail.send(emailTemplate).then().catch((err:any) => {
//             console.log(err.message)
//         })


//         return;
//     })

/**
 * Cloud functions - END
 */
