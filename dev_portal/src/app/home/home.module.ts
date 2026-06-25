import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';

import { HomeRoutingModule } from './home-routing.module';
import { MaterialModule } from '../shared/modules/material/material.module';
import { ApiModule } from '../api/api.module';
import { HomeLayoutComponent } from './home-layout/home-layout.component';
import { MainNavComponent } from './main-nav/main-nav.component';
import { SideNavComponent } from './side-nav/side-nav.component';
import { SettingsModule } from '../settings/settings.module';


@NgModule({
  declarations: [
    HomeLayoutComponent,
    MainNavComponent,
    SideNavComponent
  ],
  imports: [
    CommonModule,
    HomeRoutingModule,
    MaterialModule,
    ApiModule,
    SettingsModule
  ]
})
export class HomeModule { }
