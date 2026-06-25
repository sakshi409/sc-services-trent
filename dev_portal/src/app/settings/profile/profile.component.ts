import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { CustomerService } from 'src/app/core/services/customer.service';
import firebase from 'firebase/compat/app';
import { WindowService } from 'src/app/core/services/window.service';
import { Customer } from 'src/app/core/models/customer';
import { environment } from 'src/environments/environment';
import { getAuth, RecaptchaVerifier, EmailAuthProvider, linkWithCredential, onAuthStateChanged } from 'firebase/auth';
import { ActivatedRoute } from '@angular/router';

@Component({
  selector: 'app-profile',
  templateUrl: './profile.component.html',
  styleUrls: ['./profile.component.scss']
})
export class ProfileComponent implements OnInit {

  form_title: string = 'Profile Details';
  profileForm: FormGroup | any;
  windowRef: any;
  country_code: string = '';
  currentUser: any;
  profileLoaded: boolean = false;

  constructor(private _formBuilder: FormBuilder,
    private customerService: CustomerService,
    private activatedRoute: ActivatedRoute,
    private windowService: WindowService) { this.windowRef = this.windowService.window; }

  ngOnInit(): void {
    this.initForm()
    const auth = getAuth();

    onAuthStateChanged(auth, async (user) => {

      if (user) {
        this.currentUser = user
        if (this.customerService.customer) {
          
        }
        else {
          const res = await this.customerService.customerByIdPromise(user.uid)
          console.log(this.customerService.customer)
          
        }
        this.profileForm.patchValue(this.customerService.customer)
        this.profileLoaded = true;
      } else {
        // User is signed out
        // ...
      }
    });
    this.country_code = environment.country_code
    // dev env only, inject country_code: cc
    if(!environment.production){
      this.activatedRoute
      .queryParams
      .subscribe(queryParams => {
        if('cc' in queryParams){
          this.country_code = '+'+queryParams['cc']
        }
      })
    }
    
  }



  initForm() {
    this.profileForm = this._formBuilder.group({
      name: [null],
      email: [null, [Validators.required, Validators.email]],
      phone_number: [null, [Validators.required]],
      password: [null],
      phone_verified: [false],
      email_verified: [false],
    })
  }

  updateCustomerPhone() {
    if (this.profileForm.valid) {
      const user_mobile = this.country_code + this.profileForm.value.phone_number;
      console.log(user_mobile);

      this.linkwithPhone(user_mobile);
    }
  }

  updateCustomerEmail() {
    if (this.profileForm.valid) {
      // TODO: send Email OTP > Verify OTP > then ask for new password
      let password = window.prompt(`Enter new password for ${this.profileForm.value.email}`);
      if (!password) {
        return;
      }
      const credential = EmailAuthProvider.credential(this.profileForm.value.email, password);
      linkWithCredential(this.currentUser, credential)
        .then(async (usercred) => {
          const user = usercred.user;
          const customer: Customer = {
            id: this.currentUser.uid,
            email: this.profileForm.value.email,
            email_verified: true
          }
          await this.customerService.customerPartialUpdate(customer).then((result) => {
  
          })
          console.log("Account linking success", user);
        }).catch((error) => {
          console.log("Account linking error", error);
        });
    }
  }

  linkwithPhone(user_mobile: string) {
    var appVerifier = new firebase.auth.RecaptchaVerifier(
      'sign-in-button', {size: 'invisible'});
    firebase.auth().currentUser?.linkWithPhoneNumber(user_mobile, appVerifier)
      .then((confirmationResult) => {
        // At this point SMS is sent. Ask user for code.
        let code = window.prompt(`Enter OTP sent to ${user_mobile}`);
        if (code !== null) {
          return confirmationResult.confirm(code);
        } else {
          return null
        }
      })
      .then(async (result) => {
        console.log(result)
        const customer: Customer = {
          id: this.currentUser.uid,
          phone_number: user_mobile,
          phone_verified: true

        }
        await this.customerService.customerPartialUpdate(customer).then((result) => {

        })
        // Phone credential now linked to current user.
        // User now can sign in with email/pass or phone.
      })
      .catch((error) => {
        console.log(error)
        // Error occurred.
      });
  }

}
