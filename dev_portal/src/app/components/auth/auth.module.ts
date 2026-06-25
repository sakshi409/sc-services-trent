import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';

import { AuthRoutingModule } from './auth-routing.module';
import { SignInComponent } from './sign-in/sign-in.component';
import { AuthLayoutComponent } from './auth-layout/auth-layout.component';
import { MaterialModule } from 'src/app/shared/modules/material/material.module';
import { PhoneOtpComponent } from './otp/phone-otp.component';
import { EmailOtpComponent } from './otp/email-otp.component';
import { AccountDetailsComponent } from './account-details/account-details.component';
import { FormsModule, ReactiveFormsModule  } from '@angular/forms';
import { NgOtpInputModule } from  'ng-otp-input';
import { EmailPasswordComponent } from './email-password/email-password.component';


@NgModule({
  declarations: [
    SignInComponent,
    AuthLayoutComponent,
    PhoneOtpComponent,
    EmailOtpComponent,
    AccountDetailsComponent,
    EmailPasswordComponent,
  ],
  imports: [
    CommonModule,
    AuthRoutingModule,
    MaterialModule,
    ReactiveFormsModule,
    FormsModule,
    NgOtpInputModule,
  ]
})
export class AuthModule { }
