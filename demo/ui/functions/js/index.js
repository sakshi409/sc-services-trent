const functions = require("firebase-functions");
const admin = require("firebase-admin");

admin.initializeApp();

exports.demo_functions = {
  webHookFunc: functions.https.onCall(async (data, context) => {
    // function to add data to firebase collection
  }),

  startTrackJob: functions.https.onCall(async (data, context) => {
    // function to start vm
  })
};

