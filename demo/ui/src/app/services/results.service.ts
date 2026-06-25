import { Injectable } from '@angular/core';
import { Observable as __Observable, Observable } from 'rxjs';
import { AngularFirestore, AngularFirestoreCollection, Query } from '@angular/fire/firestore';
import { map as __map, filter as __filter, map } from 'rxjs/operators';
@Injectable({
  providedIn: 'root'
})
export class ResultsService {
  private collectionName = 'company_foo';
  promotions: Observable<any[]>;
  constructor(private readonly firestore: AngularFirestore) { }

  rule1List(): __Observable<any[]> {
    // console.log("ENTER1")
    return this.firestore.collection<any>(this.collectionName
      , ref => ref
        // .where('is_active', '==', is_active)
   ).doc("results").collection("maxmind", ref => ref.limit(20))
      .snapshotChanges()
      .pipe(map(actions => {
        // console.log("ENTER2")
        return actions.map(a => {
          // console.log("ENTER3")
          let data = a.payload.doc.data();

          const obj = JSON.parse(JSON.stringify(data))
          const id = a.payload.doc.id;
          // obj.dq_graph_rule = obj.dq_graph_rule_status
          // obj.dq_ip_rule = obj.dq_ip_rule_status
          // obj.dq_dti_rule = obj.dq_dti_rule_status
          obj.execution_date = data.updated_at ? data.updated_at : null
          obj.loan_application_date = data.origination_timestamp ?  new Date(data.origination_timestamp) : null
          obj['application#'] = data.application_number
          // obj["system_variables"] = JSON.parse(data.system_variables)
          const temp = data.system_variables ? JSON.parse(data.system_variables)  : {}
          delete data.system_variables
          obj._data = {
            ...data, 
            
          }
          console.log(obj)
          // delete data.system_variables
          // delete obj.system_variables
          // for (const key in obj._data) {
          //   if (key.endsWith("_status__") || key.endsWith("_outcome__")){
          //     delete obj._data[key]
          //   }
          // }
          // delete obj._data.dq_phone_graph_status
          delete obj._data.created_at
          delete obj._data.updated_at
          delete obj._data.id
          delete obj._data.origination_timestamp
          delete obj._data.errorMsg
          delete obj._data.status
          delete obj.system_variables

          // console.log(obj, data)
          console.log({ ...obj, ...temp })
          return { ...obj, ...temp };
        }).sort((a,b) => this.sortByTimestamp(a,b));
      }));
  }


  sortByTimestamp(a, b) {
    if (a.updated_at && b.updated_at) {
      if (a.updated_at.seconds > b.updated_at.seconds) {
        return -1
      }
      else if (a.updated_at.seconds < b.updated_at.seconds) {
        return 1
      }
    }
    else {
      const a_start_date = new Date(a.origination_timestamp)
      const b_start_date = new Date(b.origination_timestamp)

      if ( a_start_date > b_start_date) {
        return -1
      }
      else if ( a_start_date < b_start_date) {
        return 1 
      }
    }
    
      
    return 0
    

  }

  lastApplication(): __Observable<any[]>{
    return this.firestore.collection<any>(this.collectionName
      , ref => ref
        // .where('is_active', '==', is_active)
   ).doc("results").collection("maxmind", ref => ref.orderBy("application_number", "desc").limit(1))
      .snapshotChanges()
      .pipe(map(actions => {
        // console.log("ENTER2")
        return actions.map(a => {
          let data = a.payload.doc.data();
          const id = a.payload.doc.id;
          return {id, ...data} 
        })
      }))
  }

  offerSet(data: any): Promise<any> {
    const id = data.id
    // order.created_at = firebase.firestore.Timestamp.now()
    // order.updated_at = firebase.firestore.Timestamp.now() 
    data.created_at = new Date()
    // data.updated_at = new Date()
    return new Promise((resolve, reject) => {
      this.firestore.collection<any>(this.collectionName).doc("results").collection("maxmind").doc(id).set(data).then(res => {
        resolve(res);
      }, err => {
        reject(err)
      })
    });
  }

  offerJobStatus(id: string): Observable<any> {
    return this.firestore.collection<any>(this.collectionName).doc("results").collection("maxmind").doc(id)
    .valueChanges();
  }

  createDocId() {
    return this.firestore.createId()
  }
}
