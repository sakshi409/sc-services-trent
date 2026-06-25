import { Component, OnInit, Injectable  } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router'
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { AngularFireAuth } from '@angular/fire/compat/auth';
import firebase from 'firebase/compat/app';
import { WindowService } from 'src/app/core/services/window.service';
import { AuthService } from 'src/app/core/services/auth.service';
import { MatSnackBar, MatSnackBarConfig } from '@angular/material/snack-bar';
import { CustomerService } from 'src/app/core/services/customer.service';
import { take } from 'rxjs/operators';
import { getAuth, RecaptchaVerifier, signInWithPhoneNumber } from 'firebase/auth';
import { CloudFunctionsService } from 'src/app/core/services/cloud-functions.service';
import { environment } from 'src/environments/environment';
import { Customer } from 'src/app/core/models/customer';


@Component({
  selector: 'app-sign-in',
  templateUrl: './sign-in.component.html',
  styleUrls: ['./sign-in.component.scss']
})

@Injectable({
  providedIn: 'root'
})
export class SignInComponent implements OnInit {

  form_title: string = 'Welcome to SeatCash';
  windowRef: any;
  loginFormGroup: FormGroup | any;
  fireAuth = getAuth();
  country_code:string = '';

  constructor(private auth: AngularFireAuth,
    private _formBuilder: FormBuilder,
    private authService: AuthService,
    private router: Router,
    private snackBar: MatSnackBar,
    private customerService: CustomerService,
    private cloudFunctionService: CloudFunctionsService,
    private activatedRoute: ActivatedRoute,
    private windowService: WindowService,) { this.windowRef = this.windowService.window; }

  ngOnInit(): void {
    this.initForm();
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
    this.loginFormGroup = this._formBuilder.group({
      phoneEmailField: ['',[Validators.required]],
    })
  }


  loginCustomer() {
    console.log(this.loginFormGroup.value)
    if (this.loginFormGroup.value.phoneEmailField) {
      let phoneEmailField = this.loginFormGroup.value.phoneEmailField as string;
      let emailRegex = /\S+@\S+\.\S+/
      let phoneRegex = /^[0-9]/
      if (emailRegex.test(phoneEmailField)) {
        const user_email = this.loginFormGroup.value.phoneEmailField.replace(/^\s+|\s+$/g, '')
        console.log('email entered',user_email)
        this.continueWithEmail(user_email)
      } else if (phoneRegex.test(phoneEmailField)) {
        this.windowRef.recaptchaVerifier = new RecaptchaVerifier('sign-in-button', {
          'size': 'invisible',
          'callback': (response: any) => {
            // console.log(response)
            // reCAPTCHA solved, allow signInWithPhoneNumber.
           
          }
        }, this.fireAuth);
        const user_mobile = this.country_code+this.loginFormGroup.value.phoneEmailField;
        console.log(user_mobile);
        
        this.onPhoneSignInSubmit(user_mobile); 
      }
      else {
        console.log('Enter valid input')
        return
      }
    } else {
      this.loginFormGroup.markAllAsTouched();
      console.log('no field found!');
    }
  }

  googleSignUpClickEvent(){
    this.authService.signInWithGoogle();
  }

  onPhoneSignInSubmit(user_mobile:string){
    const appVerifier = this.windowRef.recaptchaVerifier;
    // this.linkwithPhone(user_mobile, appVerifier)
    signInWithPhoneNumber(this.fireAuth, user_mobile, appVerifier)
    .then((confirmationResult:any) => {
      // SMS sent. Prompt user to type the code from the message, then sign the
      // user in with confirmationResult.confirm(code).
      
      this.windowRef.confirmationResult = confirmationResult;
      this.windowRef.phone = user_mobile
      this.router.navigate(['/auth/phone_otp'])
      // ...
    }).catch((error:any) => {
      // Error; SMS not sent
      // ...
    });
  }

  continueWithEmail(email:string) {
    this.windowRef.email = email
    firebase.auth().fetchSignInMethodsForEmail(email)
      .then(async (returnList) => {
        console.log(returnList)
        if (returnList.length == 0) {
          // new email, send OTP
          const data = {email:email}
          this.sendEmailOTP(data);
        } 
        else {
          // account exists for the given email
          if(returnList.includes('google.com')){
            // already signed up with google
            this.googleSignUpClickEvent();
          }
          else{
            // fetch file to check if the email verified
            await this.customerSearchByEmail(email)
          }
        }
      })
      .catch((err) => {
        console.log(err);
      });
  }

  customerSearchByEmail(value: string){
    this.customerService.customerSearch('email', value)
      .pipe(take(1))
      .subscribe(res => {
        if (res.length) {
          console.log(res)
          const currentCustomer = res[0]
          this.customerService.customer = currentCustomer
          if(currentCustomer['email_verified'] == true){
            // ask password
            this.router.navigate(['/auth/email_password']);
          }
          else {
            // send OTP to verify the email
            const data = {email:value}
            this.sendEmailOTP(data);
          }
        }
        
      },err => console.log(err))
  }

  sendEmailOTP(data:{email:string}){
    this.cloudFunctionService.useHttpCallable(data,"sendEmailOTP")
      .then(res => {
        console.log(res)
        if(res && res.status){
          if(res.status === "success"){
            this.router.navigate(['/auth/email_otp'])
          }
          else if(res.status === "error"){
            console.log(res.data)
            this.showSnackBar("Something went wrong.")
          }
        }
      })
      .catch(err => console.log(err))
  }

  showSnackBar(name:any): void {
    const config: any = new MatSnackBarConfig();
    config.duration = 3000;
    this.snackBar.open(name, 'OK', config);
  }

}
