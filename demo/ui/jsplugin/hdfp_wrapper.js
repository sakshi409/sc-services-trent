function sendRequest(userID, domain, data = '{"key":"Value"}', others = '{}', fpid = 'xyz123') {
    // TODO: Add base64 encoding to data both on script side and Google function side.
    var endpoint = `https://us-central1-hudsondata-project-infinity.cloudfunctions.net/auth_user_domain`;
    (async () => {
    const rawResponse = await fetch(endpoint , {
      method: 'POST',
      headers: {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({"userid":userID,"domain":domain,"fpid":fpid,"data":data,"others":others})
    });
    const content = await rawResponse.json();
    console.log(content);
    })();
    console.log(JSON.stringify({"userid":userID,"domain":domain,"fingerprint id":fpid, "data":data,"others":others}));
}

// function send 
function sendFPData(w, userId = '', customData = []) {
    var hasConsole = typeof console !== "undefined";
    domain = w.location.hostname;

    var fingerprintReport = function() {
        Fingerprint2.get(function(components) {
            var murmur = Fingerprint2.x64hash128(components.map(function(pair) {
                return pair.value
            }).join(), 31)
            var details = ""
            if (hasConsole) {
                //console.log("time", time);
                console.log("fingerprint hash", murmur);
            }

            var fpData = {'userId': userId, 'domain': domain, 'fp': murmur};
            for (var index in components){
              var obj = components[index];
              key = obj.key;
              val = obj.value;
              fpData[key] = val;
            }
            
            //MAIN_DATA = JSON.stringify(components);
            encoded_data = '';
            sendRequest(fpData);
        })
        //encoded_data = btoa(MAIN_DATA);
    }

    var cancelId;
    var cancelFunction;

    // Time system code
    if (window.requestIdleCallback) {
        cancelId = requestIdleCallback(fingerprintReport);
        cancelFunction = cancelIdleCallback;
    } else {
        cancelId = setTimeout(fingerprintReport, 300);
        cancelFunction = clearTimeout;
    }
}


var wrapFunction = function(fn, context, params) {
    return function() {
        fn.apply(context, params);
    };
}