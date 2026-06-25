import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { AccountDetailsComponent } from './account-details/account-details.component';
import { AuthLayoutComponent } from './auth-layout/auth-layout.component';
import { EmailPasswordComponent } from './email-password/email-password.component';
import { EmailOtpComponent } from './otp/email-otp.component';
import { PhoneOtpComponent } from './otp/phone-otp.component';
import { SignInComponent } from './sign-in/sign-in.component';
import { AuthGuard } from 'src/app/core/guards/auth.guard';

const routes: Routes = [
  {
    path: '',
    component: AuthLayoutComponent,
    children: [
      {
        path: '',
        component: SignInComponent
      },
      {
        path: 'email_otp',
        component: EmailOtpComponent
      },
      {
        path: 'phone_otp',
        component: PhoneOtpComponent,
        // canActivateChild : [AuthGuard]
      },
      {
        path: 'account_details',
        component: AccountDetailsComponent,
        // canActivate : [AuthGuard],
      },
      {
        path: 'email_password',
        component: EmailPasswordComponent
      }
    ]
  }
];

@NgModule({
  imports: [RouterModule.forChild(routes)],
  exports: [RouterModule]
})
export class AuthRoutingModule { }
