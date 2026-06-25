import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class EventsService {
  data: BehaviorSubject<any> = new BehaviorSubject<any>([])
  data$ 
  constructor() { 
    this.data$ = this.data.asObservable()
  }

  async getData(){
    const headers = {
      'Accept': 'application/json',
      'Content-Type': 'application/json'
    }

const url = "https://us-central1-hudsondata-project-infinity.cloudfunctions.net/pulsar_event_data"
let resp = await fetch(url,
  {
    method: "POST",
    headers: headers,
    // body: JSON.stringify(data)
  })
  .then(function (res) { return res.json(); })
  .then(function (data) {
    if (data) {
      return data.data
    }
  })
  .catch(err => console.log(err))

  resp.map(data => {
    if (data.requested_loan_amount){
      data.loan_amount = data.requested_loan_amount 
    }
  })
  
  this.data.next(resp)
  console.log(resp)
  }

  getPulsarEvents(): Observable<any>{
    return this.data$
  }
}
