import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';

import { ApiRoutingModule } from './api-routing.module';
import { ApiCardComponent } from './api-card/api-card.component';
import { ApiListComponent } from './api-list/api-list.component';
import { ApiDetailComponent } from './api-detail/api-detail.component';
import { ApiOverviewComponent } from './api-overview/api-overview.component';
import { ApiDocumentationComponent } from './api-documentation/api-documentation.component';
import { ApiPricingComponent } from './api-pricing/api-pricing.component';
import { SharedModule } from '../shared/shared.module';
import { FormsModule } from '@angular/forms';



@NgModule({
  declarations: [
    ApiCardComponent,
    ApiListComponent,
    ApiDetailComponent,
    ApiOverviewComponent,
    ApiDocumentationComponent,
    ApiPricingComponent
  ],
  imports: [
    CommonModule,
    ApiRoutingModule,
    SharedModule,
    FormsModule
  ],
  exports: [
    ApiCardComponent,
    ApiListComponent,
    ApiDetailComponent,
    ApiOverviewComponent,
    ApiDocumentationComponent,
    ApiPricingComponent
  ]
})
export class ApiModule { }
