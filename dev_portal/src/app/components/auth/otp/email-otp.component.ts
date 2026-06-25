import { Component, OnInit } from '@angular/core';
import { MatSnackBar, MatSnackBarConfig } from '@angular/material/snack-bar';
import { Router } from '@angular/router';
import { CloudFunctionsService } from 'src/app/core/services/cloud-functions.service';
import { WindowService } from 'src/app/core/services/window.service';
import { getAuth, updateEmail } from "firebase/auth";

@Component({
  selector: 'app-email-otp',
  templateUrl: './otp.component.html',
  styleUrls: ['./otp.component.scss']
})
export class EmailOtpComponent implements OnInit {

  form_title: string = 'Enter OTP';
  auth_provider: string = '';
  otp:string = '';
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
  windowRef:any;

  constructor(
    private windowService: WindowService,
    private cloudFunctionService: CloudFunctionsService,
    private router: Router,
    private snackBar: MatSnackBar,
  ) { this.windowRef = this.windowService.window; }
  
  onOtpChange(otpCode:any){
    this.otp = otpCode
  }

  ngOnInit(): void {
    if(this.windowRef && this.windowRef.email){
      this.auth_provider = this.windowRef.email
    }
  }

  submit(){
    const data = {email:this.auth_provider,otp:this.otp};
    this.cloudFunctionService.useHttpCallable(data,"verifyEmailOTP")
    .then(res => {
      console.log(res)
      // TODO: check if res.status is approved
      if(res && res.status === "success"){
        if(res && res.data === "approved"){
          const auth = getAuth();
          if(auth.currentUser)
          updateEmail(auth.currentUser, this.auth_provider).then(() => {
            // Email updated!
            // ...
          }).catch((error) => {
            // An error occurred
            // ...
          });
          this.router.navigate(['/auth/account_details'])
        }
      }
      else if(res.status === "error"){
        console.log(res.data)
        this.showSnackBar("Something went wrong.")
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
