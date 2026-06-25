import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { getAuth, onAuthStateChanged, createUserWithEmailAndPassword } from "firebase/auth";
import { Customer } from 'src/app/core/models/customer';
import { CustomerService } from 'src/app/core/services/customer.service';
import { WindowService } from 'src/app/core/services/window.service';

@Component({
  selector: 'app-account-details',
  templateUrl: './account-details.component.html',
  styleUrls: ['./account-details.component.scss']
})
export class AccountDetailsComponent implements OnInit {

  form_title: string = 'Congratulations!';
  signUpForm: FormGroup | any;
  phoneNumber: string = '';
  currentUser: any;
  auth_provider_id: string = 'email';
  windowRef: any;

  constructor(private _formBuilder: FormBuilder,
    private router: Router,
    private customerService: CustomerService,
    private windowService: WindowService,) { this.windowRef = this.windowService.window; }

  ngOnInit(): void {
    this.initForm()
    const auth = getAuth();

    onAuthStateChanged(auth, (user) => {

      if (user) {
        this.currentUser = user
        console.log(user)
        if(user.emailVerified){
          this.signUpForm.patchValue({
            email_verified : true,
            email: user.email
          })
        }
        if (user.phoneNumber) {
          this.signUpForm.patchValue({
            phone_verified : true,
            phone_number: user.phoneNumber
          })
        }
        this.auth_provider_id = user.providerData[0].providerId
      } else {
        // User is signed out
        // ...
      }
    });

    if(this.windowRef && this.windowRef.email){
      this.signUpForm.patchValue({
        email_verified : true,
        email: this.windowRef.email
      })
      if(this.auth_provider_id === 'email'){
        this.signUpForm.controls['password'].setValidators(Validators.required)
      }
    }
  }

  initForm() {
    this.signUpForm = this._formBuilder.group({
      name: [null],
      email: [null,[Validators.email]],
      phone_number: [null,],
      password: [null],
      phone_verified: [false],
      email_verified: [false]
    })
  }

  crateMember() {

    console.log(this.signUpForm.value)

    if (this.signUpForm.valid) {

      if(this.auth_provider_id === 'email'){
        const auth = getAuth();
        createUserWithEmailAndPassword(auth, this.signUpForm.value.email, this.signUpForm.value.password)
          .then((userCredential) => {
            // Signed in 
            const user = userCredential.user;
            this.createMemberDoc();
          })
          .catch((error) => {
            console.log(error)
          });
      }
      else{
        // user exists, only create doc
        this.createMemberDoc();
      }

      
    } else {
      this.signUpForm.markAllAsTouched()
      console.log('Enter details')
    }
  }

  createMemberDoc(){
    const member: Customer = {
      name: this.signUpForm.value.name,
      email: this.signUpForm.value.email,
      phone_number: this.signUpForm.value.phone_number,
      phone_verified : this.signUpForm.value.phone_verified,
      email_verified : this.signUpForm.value.email_verified
    }

    this.customerService.customerSetID(member,this.currentUser.uid)
    .then((resMember: Customer) => {
      console.log(resMember)
      this.router.navigate([''])
    })
  }

}
