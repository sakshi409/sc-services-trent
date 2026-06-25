import { Component, OnInit } from '@angular/core';
import { WindowService } from 'src/app/core/services/window.service';
import firebase from 'firebase/compat/app';
import { Router } from '@angular/router';
import { CustomerService } from 'src/app/core/services/customer.service';
import { take } from 'rxjs/operators';
@Component({
  selector: 'app-phone-otp',
  templateUrl: './otp.component.html',
  styleUrls: ['./otp.component.scss']
})
export class PhoneOtpComponent implements OnInit {

  form_title: string = 'Enter OTP';
  auth_provider: string = '';
  otp:string = '';
  windowRef: any;
  submitted = false;
  invalidOTP = false;
  config = {
    allowNumbersOnly: true,
    length: 6,
    isPasswordInput: false,
    disableAutoFocus: false,
    placeholder: '',
    inputClass: 'otp-input-field',
  };

  constructor(private windowService: WindowService,
    private customerService: CustomerService,
    private router: Router,) { this.windowRef = this.windowService.window; }

  ngOnInit(): void {
    console.log(this.windowRef.confirmationResult)
    if(this.windowRef.phone){
      this.auth_provider = this.windowRef.phone
    }
  }



  onOtpChange(otpCode:any){
    this.submitted = false
    this.invalidOTP = false
    this.otp = otpCode
  }

  submit(){
    this.submitted = true;
    console.log(this.otp)
    // to signin the user
    // this.windowRef.confirmationResult.confirm(this.otp).then((result:any) => {
    //   // User signed in successfully.
    //   // const user = result.user;
    //   // ...
    // }).catch((error:any) => {
    //   console.log(error)
    //   // User couldn't sign in (bad verification code?)
    //   // ...
    // });
    var credential = firebase.auth.PhoneAuthProvider.credential(this.windowRef.confirmationResult.verificationId, this.otp)
      firebase.auth().signInWithCredential(credential).then((response:any) => {
        console.log(response)
        this.windowRef = null
        this.customerSearch('phone_number', this.auth_provider)
      }).catch((error:any) =>{
        console.log(error)
        this.invalidOTP = true
      })
    
  }

  customerSearch(key: string, value: string){
    this.customerService.customerSearch(key, value)
            .pipe(take(1))
            .subscribe(res => {
              if (res.length && res[0].phone_verified) {
                this.customerService.customer = res[0]
                console.log(res)
                this.router.navigate([''])
                //send to landing page
              }
              else{
                console.log('customer not found')
                this.router.navigate(['/auth/account_details'])
              }
              
            },err => console.log(err))
  }

}
