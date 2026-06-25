import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { MatSnackBar, MatSnackBarConfig } from '@angular/material/snack-bar';
import { Router } from '@angular/router';
import { getAuth, signInWithEmailAndPassword, sendPasswordResetEmail } from "firebase/auth";
import { WindowService } from 'src/app/core/services/window.service';

@Component({
  selector: 'app-email-password',
  templateUrl: './email-password.component.html',
  styleUrls: ['./email-password.component.scss']
})
export class EmailPasswordComponent implements OnInit {

  form_title: string = 'Welcome to SeatCash';
  signInForm: FormGroup | any;
  windowRef: any;
  
  constructor(private _formBuilder: FormBuilder,
    private router: Router,
    private snackBar: MatSnackBar,
    private windowService: WindowService,) { this.windowRef = this.windowService.window; }

  ngOnInit(): void {
    if(this.windowRef.email){
      // email is in global reference
      this.initForm()
    }
    else{
      this.router.navigate(['/auth'])
    }
    
  }

  initForm() {
    this.signInForm = this._formBuilder.group({
      password: [null, [Validators.required]]
    })
  }

  signInWithEmailPassword(){
    const auth = getAuth();
    signInWithEmailAndPassword(auth, this.windowRef.email, this.signInForm.value.password)
      .then((userCredential) => {
        // Signed in 
        const user = userCredential.user;
        this.router.navigate([''])
      })
      .catch((error) => {
        console.log(error)
      });
  }

  sendPasswordResetLink(){
    const auth = getAuth();
    sendPasswordResetEmail(auth, this.windowRef.email)
    .then(() => {
      this.showSnackBar("Password reset email sent!");
    })
    .catch((error:any) => {
      const errorCode = error.code;
      const errorMessage = error.message;
      // ..
    });
  }

  showSnackBar(name:any): void {
    const config: any = new MatSnackBarConfig();
    config.duration = 3000;
    this.snackBar.open(name, 'OK', config);
  }

}
