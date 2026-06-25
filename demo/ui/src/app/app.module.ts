import { BrowserModule } from '@angular/platform-browser';
import { NgModule, NO_ERRORS_SCHEMA } from '@angular/core';

import { AppRoutingModule } from './app-routing.module';
import { AppComponent } from './app.component';
import { AngularFireModule } from '@angular/fire';
import { AngularFireDatabaseModule } from '@angular/fire/database';
import { environment } from '../environments/environment';
import { HomeComponent } from './components/home/home.component';
import { AngularFirestore, SETTINGS } from '@angular/fire/firestore';
import { BrowserAnimationsModule } from '@angular/platform-browser/animations';
import { MaterialModule } from './shared/modules/material/material.module';
import { SimpleTableModule } from './components/simple-table/simple-table.module';
import { PipeModule } from './util/pipes/pipe.module';
import { AngularFireAuth } from '@angular/fire/auth';
import { LoanApplyComponent } from './components/loan-apply/loan-apply.component';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { OwlDateTimeModule, OwlNativeDateTimeModule } from 'ng-pick-datetime';
import { NgxMaskModule, IConfig} from 'ngx-mask';
import { CurrencyMaskInputMode, NgxCurrencyModule } from 'ngx-currency';
import { ContactComponent } from './components/contact/contact.component';
import { ProgressContainerComponent } from './components/progress-container/progress-container.component';
import { HttpClientModule } from '@angular/common/http';
import { OffersComponent } from './components/offers/offers.component';
import { EventsComponent } from './components/events/events.component';


const maskConfig: Partial<IConfig> ={
  validation: false,
};

export const customCurrencyMaskConfig = {
  align: "left",
  allowNegative: false,
  allowZero: true,
  decimal: ".",
  precision: 0,
  prefix: "$ ",
  suffix: "",
  thousands: ",",
  nullable: true,
  min: 0,
  max: 10000000,
  inputMode: CurrencyMaskInputMode.FINANCIAL
};

@NgModule({
  declarations: [
    AppComponent,
    HomeComponent,
    LoanApplyComponent,
    ContactComponent,
    ProgressContainerComponent,
    OffersComponent,
    EventsComponent
  ],
  imports: [
    BrowserModule,
    SimpleTableModule,
    PipeModule,
    AngularFireModule.initializeApp(environment.firebaseConfig),
    AngularFireDatabaseModule,
    AppRoutingModule,
    BrowserAnimationsModule,
    MaterialModule,
    ReactiveFormsModule,
    FormsModule,
    OwlDateTimeModule,
    OwlNativeDateTimeModule,
    NgxMaskModule.forRoot(maskConfig),
    NgxCurrencyModule.forRoot(customCurrencyMaskConfig),
    HttpClientModule
  ],
  providers: [AngularFirestore, AngularFireAuth, HttpClientModule],
  bootstrap: [AppComponent],
  schemas: [NO_ERRORS_SCHEMA],
  entryComponents: [
    ProgressContainerComponent
  ]
})
export class AppModule { }
