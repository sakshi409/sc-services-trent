import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';

import { SettingsRoutingModule } from './settings-routing.module';
import { ProfileComponent } from './profile/profile.component';
import { SubscriptionListComponent } from './subscription-list/subscription-list.component';
import { SubscriptionCardComponent } from './subscription-card/subscription-card.component';
import { StatementListComponent } from './statement-list/statement-list.component';
import { StatementCardComponent } from './statement-card/statement-card.component';
import { SettingsComponent } from './settings/settings.component';
import { SharedModule } from '../shared/shared.module';
import { ReactiveFormsModule, FormsModule } from '@angular/forms';


@NgModule({
  declarations: [
    ProfileComponent,
    SubscriptionListComponent,
    SubscriptionCardComponent,
    StatementListComponent,
    StatementCardComponent,
    SettingsComponent
  ],
  imports: [
    CommonModule,
    SettingsRoutingModule,
    SharedModule,
    ReactiveFormsModule,
    FormsModule,
  ]
})
export class SettingsModule { }
