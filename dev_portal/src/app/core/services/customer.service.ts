import { Injectable } from '@angular/core';
import { Customer } from '../models/customer';
import { AngularFirestore } from '@angular/fire/compat/firestore';
import { Router } from '@angular/router';
import { Observable as __Observable, throwError as __throwError, Observable, BehaviorSubject, of, EMPTY } from 'rxjs';
import { map as __map, filter as __filter, catchError as __catchError, tap, catchError, shareReplay, map, take } from 'rxjs/operators';

@Injectable({
  providedIn: 'root'
})
export class CustomerService {
  private collectionName = 'customers';
  customer$ = new BehaviorSubject<any>(null);

  constructor(private firestore: AngularFirestore,
    private router: Router,) {
      this.customer$.asObservable();
     }

  set customer(customer: Customer) {
    if (customer) {
      this.customer$.next(customer);
    }
  }
  get customer(): Customer {
    return this.customer$.value;
  }

  customerCreate(customer: Customer): Promise<Customer> {
    customer.created_at = new Date()
    customer.updated_at = new Date()
    return new Promise((resolve, reject) => {
      this.firestore.collection<Customer>(this.collectionName).add(customer).then(res => {
        console.log(res)
        this.router.navigate([''])
      }).catch(err => {
        reject(err);
        console.log("cce", err.message);
      })
    });
  }

  customerSearch(filterKey: string, filterValue: any): __Observable<Customer[]> {
    console.log("filterkey", filterKey, filterValue)
    const searchRef = this.firestore.collection<Customer|any>(this.collectionName,
      ref => ref.where(filterKey, '==', filterValue)
    )
      .snapshotChanges()
      .pipe(map(actions => {
        return actions.map(a => {
          const data = a.payload.doc.data() as Customer;
          const id = a.payload.doc.id;
          return { id, ...data };
        });
      }));
    return searchRef;
  }

  customerSetID(customer: Customer, id: string): Promise<any> {
    customer.name = customer.name?.toLocaleLowerCase();
    customer.created_at = new Date()
    customer.updated_at = new Date()
    return new Promise((resolve, reject) => {
      this.firestore.collection<Customer>(this.collectionName).doc(id).set(customer).then(res => {
        resolve(res);
        this.customerByIdPromise(id).then((res)=> {
          this.customer = res
        })
      }, err => {
        reject(err)
      })
    });
  }

  customerByIdPromise(id: any): Promise<Customer> {
    return new Promise((resolve, reject) => {
      this.firestore.collection<Customer>(this.collectionName).doc(id).get().toPromise().then((querySnapshot:any) => {
        if (querySnapshot.exists) {
          var item = querySnapshot.data()
          // console.log(item)
          this.customer = item
          item.id = querySnapshot.id
          resolve(item)
        }
        else {
          this.router.navigate(['/auth/account_details'])
          reject([])
        }
      })
        .catch( (error) => {
          this.router.navigate(['/auth/account_details'])
          reject([])
        });
    });
  }

  customerPartialUpdate(customer: Customer): Promise<any> {
    const id = customer.id;
    customer.updated_at = new Date()
    delete customer.id;
    return new Promise((resolve, reject) => {
      this.firestore.collection<Customer>(this.collectionName).doc(id).update(customer).then(res => {
        resolve(res);
      }, err => {
        reject(err);
      })

    });
  }


}
