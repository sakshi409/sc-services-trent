import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';

import { SimpleTableComponent } from './simple-table.component';
import { MaterialModule } from 'src/app/shared/modules/material/material.module';

import { PipeModule } from 'src/app/util/pipes/pipe.module';
import { NgxMaskModule } from 'ngx-mask';
import { NgxCurrencyModule } from 'ngx-currency';

@NgModule({
  imports: [
    CommonModule,
    MaterialModule,
    PipeModule,
    NgxMaskModule,
    NgxCurrencyModule
  ],
  declarations: [SimpleTableComponent,],
  exports: [SimpleTableComponent]
})
export class SimpleTableModule { }