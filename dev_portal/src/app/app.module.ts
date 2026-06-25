import { NgModule, CUSTOM_ELEMENTS_SCHEMA , NO_ERRORS_SCHEMA } from '@angular/core';
import { BrowserModule } from '@angular/platform-browser';
import { FormsModule, ReactiveFormsModule  } from '@angular/forms';
import { AppRoutingModule } from './app-routing.module';
import { AppComponent } from './app.component';
import { BrowserAnimationsModule } from '@angular/platform-browser/animations';
import { HttpClientModule } from '@angular/common/http';
import { AuthHandler } from './core/auth.handler';
import { MaterialModule } from './shared/modules/material/material.module';
import { HelloWorldComponent } from './components/hello-world/hello-world.component';
import { provideFirebaseApp, getApp, initializeApp } from '@angular/fire/app';
import { getFirestore, provideFirestore } from '@angular/fire/firestore';
import { environment } from '../environments/environment';
import { FIREBASE_OPTIONS } from '@angular/fire/compat';
import { AuthGuard } from 'src/app/core/guards/auth.guard';
import { ApiModule } from './api/api.module';
import { HomeModule } from './home/home.module';
import { SharedModule } from './shared/shared.module';
// import { provideFunctions, getFunctions, connectFunctionsEmulator } from "@angular/fire/functions";

@NgModule({
  declarations: [
    AppComponent,
    HelloWorldComponent
  ],
  imports: [
    BrowserModule,
    AppRoutingModule,
    BrowserAnimationsModule,
    HttpClientModule,
    ReactiveFormsModule,
    FormsModule,
    ApiModule,
    HomeModule,
    SharedModule,
    provideFirebaseApp(() => initializeApp(environment.firebaseConfig)),
    provideFirestore(() => getFirestore()),
    // provideFunctions(() => {
    //   const fn = getFunctions(getApp())
    //   if ( !environment.production )
    //     connectFunctionsEmulator( fn, 'localhost' , 5001 );
    //   return ( fn );
    // }),
  ],
  providers: [AuthGuard, AuthHandler, { provide: FIREBASE_OPTIONS, useValue: environment.firebaseConfig }],
  bootstrap: [AppComponent],
  schemas: [NO_ERRORS_SCHEMA, CUSTOM_ELEMENTS_SCHEMA],
})
export class AppModule { }
