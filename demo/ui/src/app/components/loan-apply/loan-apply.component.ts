import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { SpinnerService } from 'src/app/services/spinner.service';
import { HttpClient } from "@angular/common/http";
import { catchError, tap, map, take } from "rxjs/operators";
import { Observable } from 'rxjs';
import { ResultsService } from 'src/app/services/results.service';
import { MatSnackBar, MatSnackBarConfig } from '@angular/material';
import * as Fingerprint2 from 'jsplugin/hdfp.js';
import { CookieService } from 'src/app/services/cookie.service';

@Component({
  selector: 'app-loan-apply',
  templateUrl: './loan-apply.component.html',
  styleUrls: ['./loan-apply.component.scss']
})
export class LoanApplyComponent implements OnInit {

  constructor(
    private fb: FormBuilder,
    private router: Router,
    private spinnerService: SpinnerService,
    private http: HttpClient,
    private resultsService: ResultsService,
    private snackBar: MatSnackBar,
    private activatedRoute: ActivatedRoute,
    private cookieService: CookieService) { }
  formGroup: FormGroup = null;

  states = [{ 'label': 'Alabama', 'value': 'AL' }, { 'label': 'Alaska', 'value': 'AK' }, { 'label': 'Arizona', 'value': 'AZ' }, { 'label': 'Arkansas', 'value': 'AR' }, { 'label': 'California', 'value': 'CA' }, { 'label': 'Colorado', 'value': 'CO' }, { 'label': 'Connecticut', 'value': 'CT' }, { 'label': 'Delaware', 'value': 'DE' }, { 'label': 'Florida', 'value': 'FL' }, { 'label': 'Georgia', 'value': 'GA' }, { 'label': 'Hawaii', 'value': 'HI' }, { 'label': 'Idaho', 'value': 'ID' }, { 'label': 'Illinois', 'value': 'IL' }, { 'label': 'Indiana', 'value': 'IN' }, { 'label': 'Iowa', 'value': 'IA' }, { 'label': 'Kansas', 'value': 'KS' }, { 'label': 'Kentucky', 'value': 'KY' }, { 'label': 'Louisiana', 'value': 'LA' }, { 'label': 'Maine', 'value': 'ME' }, { 'label': 'Maryland', 'value': 'MD' }, { 'label': 'Massachusetts', 'value': 'MA' }, { 'label': 'Michigan', 'value': 'MI' }, { 'label': 'Minnesota', 'value': 'MN' }, { 'label': 'Mississippi', 'value': 'MS' }, { 'label': 'Missouri', 'value': 'MO' }, { 'label': 'Montana', 'value': 'MT' }, { 'label': 'Nebraska', 'value': 'NE' }, { 'label': 'Nevada', 'value': 'NV' }, { 'label': 'New Hampshire', 'value': 'NH' }, { 'label': 'New Jersey', 'value': 'NJ' }, { 'label': 'New Mexico', 'value': 'NM' }, { 'label': 'New York', 'value': 'NY' }, { 'label': 'North Carolina', 'value': 'NC' }, { 'label': 'North Dakota', 'value': 'ND' }, { 'label': 'Ohio', 'value': 'OH' }, { 'label': 'Oklahoma', 'value': 'OK' }, { 'label': 'Oregon', 'value': 'OR' }, { 'label': 'Pennsylvania', 'value': 'PA' }, { 'label': 'Rhode Island', 'value': 'RI' }, { 'label': 'South Carolina', 'value': 'SC' }, { 'label': 'South Dakota', 'value': 'SD' }, { 'label': 'Tennessee', 'value': 'TN' }, { 'label': 'Texas', 'value': 'TX' }, { 'label': 'Utah', 'value': 'UT' }, { 'label': 'Vermont', 'value': 'VT' }, { 'label': 'Virginia', 'value': 'VA' }, { 'label': 'Washington', 'value': 'WA' }, { 'label': 'West Virginia', 'value': 'WV' }, { 'label': 'Wisconsin', 'value': 'WI' }, { 'label': 'Wyoming', 'value': 'WY' }];
  data = [
    {
      "first_name": "Steve",
      "last_name": "Rogers",
      "city": "New York",
      "ssn": "234234322",
      "requested_loan_amount": 25000,
      "email": "steve.rogers@gmail.com",
      "phone_number": "2672661479",
      "zip": "10004",
      "annual_income": 200000,
      "state": "NY",
      "address_line_1": "1 Water St.",
      "dob": new Date(Date.parse("07/04/1918"))
    },
    {
      "first_name": "Bruce",
      "last_name": "Banners",
      "city": "North Bergen",
      "ssn": "234234323",
      "requested_loan_amount": 50000,
      "email": "bruce.banners@gmail.com",
      "phone_number": "2672661479",
      "zip": "07047",
      "annual_income": 100000,
      "state": "NJ",
      "address_line_1": "225 Montgomery St.",
      "dob": new Date(Date.parse("12/18/1969"))
    },
    {
      "first_name": "Tony",
      "last_name": "Stark",
      "city": "New York",
      "ssn": "234234324",
      "requested_loan_amount": 100000,
      "email": "tony.stark@gmail.com",
      "phone_number": "2672661479",
      "zip": "10065",
      "annual_income": 160000,
      "state": "NY",
      "address_line_1": "60 E 65th St",
      "dob": new Date(Date.parse("05/29/1970"))
    }
  ]

  deviceID: string = ""
  ipAddress: string = ""
  cookie: string = ""
  cookieName: string = "lendingCookie"

  async ngOnInit() {
    this.initForm()
    this.activatedRoute
    .queryParams
    .subscribe(params => {
      console.log(params)
      if (params && params.patch) {
        const data = this.data[parseInt(params.patch)]
        if (data){
          this.formGroup.patchValue({
            ...data
          })
        }
      }
    })
    this.sendFPData(window)
    this.ipAddress = await this.getIpClient()

    const cookie = this.cookieService.getCookie(this.cookieName)
    if (!cookie) {
      this.cookieService.setCookie(this.cookieName, this.generateUUID(), 30)
      this.cookie = this.cookieService.getCookie(this.cookieName) 
    }
    else {
      this.cookie = cookie
    }
    console.log(this.cookie)
  }

  generateUUID() { // Public Domain/MIT
    var d = new Date().getTime();//Timestamp
    var d2 = ((typeof performance !== 'undefined') && performance.now && (performance.now()*1000)) || 0;//Time in microseconds since page-load or 0 if unsupported
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
        var r = Math.random() * 16;//random number between 0 and 16
        if(d > 0){//Use timestamp until depleted
            r = (d + r)%16 | 0;
            d = Math.floor(d/16);
        } else {//Use microseconds since page-load if supported
            r = (d2 + r)%16 | 0;
            d2 = Math.floor(d2/16);
        }
        return (c === 'x' ? r : (r & 0x3 | 0x8)).toString(16);
    });
}

  initForm(){
    this.formGroup = this.fb.group({
      requested_loan_amount: [null, [Validators.required]],
      first_name: [null, [Validators.required]],
      last_name: [null, [Validators.required]],
      dob: [null, [Validators.required]],
      phone_number: [null, [Validators.required]],
      email: [null, [Validators.required, Validators.email]],
      ssn: [null, [Validators.required]],
      address_line_1: [null, [Validators.required]],
      address_line_2: [null],
      zip: [null, [Validators.required]],
      state: [null, [Validators.required]],
      city: [null, [Validators.required]],
      annual_income: [null, [Validators.required]]
    });
  }

async submit(){
    this.formGroup.markAllAsTouched()
  
    console.log(this.formGroup.value) 
    if(this.formGroup.valid){
      this.spinnerService.createSpinner()
      const id = this.resultsService.createDocId()
      this.resultsService.lastApplication()
        .pipe(take(1))
        .subscribe(async(res) => {
          let application_number = 1
          if (res && res.length && res[0].application_number){
            application_number = res[0].application_number + 1 
          }

          const obj = await this.createObject(id, application_number) 
          await this.resultsService.offerSet(obj)
          this.resultsService.offerJobStatus(id)
            .subscribe(res => {
              console.log(res)
              if (res){
                if (res.status == "completed"){
                  let success: boolean = true
                  const temp = JSON.parse(res.system_variables)
                  console.log(temp)
                  for (let [key, value] of Object.entries(temp)) {
                    if (key.endsWith("_status__")){
                      if (value != "not_matched"){
                        success = false
                      }
                    }
                  }
                  this.spinnerService.DestroySpinner()
                  if (success){
                    this.router.navigate(["offers"], { queryParams: { loan_amount: this.formGroup.value.requested_loan_amount }, skipLocationChange: true })
                  }
                  else {
                    this.router.navigate(["contact"], { queryParams: { status: "failure" }, skipLocationChange: true })
                  }
                  
                }
                else if (res.status == "errored"){
                  console.log("error", res.errorMsg)
                  this.spinnerService.DestroySpinner() 
                  this.showSnackBar("Something went wrong with system.")
                }
              }
            })
        })

     
    }
    else {
      console.log("invalid form") 
      this.router.navigate(["contact"], { queryParams: { status: "failure" }, skipLocationChange: true })
    }
  }


  async createObject(id, application_number){
    const ip_address = this.ipAddress
    const name = this.userName(this.formGroup.value)
    const address = this.getAddress(this.formGroup.value)
    
    return {
      id,
      city: this.formGroup.value.city,
      ip_address,
      requested_loan_amount: this.formGroup.value.requested_loan_amount,
      email: this.formGroup.value.email,
      annual_income: this.formGroup.value.annual_income,
      address,
      name,
      country: "US",
      zip: this.formGroup.value.zip,
      ssn: this.formGroup.value.ssn,
      status: "queued",
      phone_number: "+1" + this.formGroup.value.phone_number,
      device_id: this.deviceID,
      cookie: this.cookie,
      origination_timestamp: new Date().toISOString(),
      application_number
    }


  }

  getIpClient():Promise<string> {
    return new Promise(async (resolve, reject) => {
      this.http.get('https://geolocation-db.com/json/')
      .subscribe(res => {
        if (res){
          resolve(res["IPv4"])
        }
       reject(null)
      },err => {
        console.error(err)
        resolve("49.36.183.146")
      })
    })
}

  userName(obj) {
  if (obj.first_name && obj.last_name) {
    return obj.first_name + " " + obj.last_name;
  } else if (obj.first_name) {
    return obj.first_name;
  } else if (obj.last_name) {
    return obj.last_name;
  }
  return "";
}

getAddress(item): string {
  if (item.address_line_2) {
    return item.address_line_1 + ', ' + item.address_line_2 + ', ' + item.city + ', ' + item.state + ' - ' + item.zip
  }
  else {
    return item.address_line_1 + ', ' + item.city + ', ' + item.state + ' - ' + item.zip
  }

}

showSnackBar(name): void {
  const config: any = new MatSnackBarConfig();
  config.duration = 10000;
  this.snackBar.open(name, 'OK', config);
}

sendFPData(w, customData = []) {

  var hasConsole = typeof console !== "undefined";
  var domain = w.location.hostname;

  const getmefingerprint2 = async () => {
    const secure = await (new Promise(resolve => {
      Fingerprint2.get((result, components) => resolve(result))
    }))
    return secure
  }
  getmefingerprint2().then((values: any) => {
    const murmur = Fingerprint2.x64hash128(values.join(""), 31);
    this.deviceID = murmur
    console.log('fingerprint:', murmur);
    // var fpData = { 'userId': "", 'domain': domain, 'fp': murmur };
    // for (var index in values) {
    //   var obj = values[index];
    //   var key = obj.key;
    //   var val = obj.value;
    //   fpData[key] = val;
    // }
    // console.log(fpData)
    // const deviceObject: Device_ID = {
    //   uuid: fpData.fp,
    //   type: 'browser',
    //   created_date: firebase.firestore.Timestamp.now(),
    //   signature: JSON.stringify(fpData),
    //   user_id: userId
    // }
  //   this.deviceIdService.deviceInfoSetID(deviceObject, fpData.fp)
  //     .then(res => {
  //       console.log('success', res)
  //     })
  //     .catch(err => {
  //       console.log('err', err)
  //     })
  })
}



}
