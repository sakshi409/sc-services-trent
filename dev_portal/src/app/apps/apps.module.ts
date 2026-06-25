import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';

import { AppsRoutingModule } from './apps-routing.module';
import { AppCardComponent } from './app-card/app-card.component';
import { AppListComponent } from './app-list/app-list.component';
import { AppDetailComponent } from './app-detail/app-detail.component';
import { AppKeyComponent } from './app-key/app-key.component';
import { SharedModule } from '../shared/shared.module';


@NgModule({
  declarations: [
    AppCardComponent,
    AppListComponent,
    AppDetailComponent,
    AppKeyComponent
  ],
  imports: [
    CommonModule,
    AppsRoutingModule,
    SharedModule
  ]
})
export class AppsModule { }
