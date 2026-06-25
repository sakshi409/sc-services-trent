import { Injectable, NgZone } from '@angular/core';
import firebase from 'firebase/compat/app';
import { AngularFireAuth } from '@angular/fire/compat/auth';
import { Router } from '@angular/router'
import { CustomerService } from './customer.service';
import { Customer } from '../models/customer';
import { take } from 'rxjs/operators';
import { BehaviorSubject, Observable } from 'rxjs';
import { getAuth, onAuthStateChanged } from "firebase/auth";


@Injectable({
  providedIn: 'root'
})
export class AuthService {

  currentUser: any;
  user: Observable<firebase.User> | any;

  constructor(private router: Router,
    private firebaseAuth: AngularFireAuth,
    public afAuth: AngularFireAuth,
    public ngZone: NgZone, // NgZone service to remove outside scope warning
    private customerService: CustomerService,) {
    this.user = firebaseAuth.authState;

    // Setting logged in user 
    // this.afAuth.authState.subscribe((user) => {
    //   if (user) {
    //     console.log(user)
    //     this.currentUser = user;
    //   } else {
    //     this.currentUser = null;
    //   }
    // });
  }

  async getToken() {
    const token = await firebase.auth().currentUser?.getIdToken()
    return token
  }


  signInWithGoogle() {
    let provider = new firebase.auth.GoogleAuthProvider();
    provider.setCustomParameters({
      prompt: 'select_account'
    });
    return firebase.auth().signInWithPopup(provider)
      .then(async value => {
        if (value) {
          console.log(value.user)
          const res = await this.customerService.customerByIdPromise(value.user?.uid)
          if (res) {
            this.customerService.customer = res
            this.router.navigate([''])
          }
          else {
            this.router.navigate(['/auth/account_details'])
          }
        }
      })
      .catch(err=>{
        console.log(err)
        console.log("failed to oauth  with google")
      })
  }

  logout() {
    firebase.auth().signOut().then(() => {
      // Sign-out successful.
      this.currentUser = null
      console.log('logged out')
      this.user = this.firebaseAuth.authState;
      this.ngZone.run(() => this.router.navigateByUrl('/auth')).then();
    }).catch((error) => {
      // An error happened.
    });
  }
}
