import { NgModule } from '@angular/core';
import { MaterialModule } from './modules/material/material.module';
import { PageHeaderComponent } from './components/page-header/page-header.component';
import { CommonModule } from '@angular/common';


@NgModule({
  declarations: [
    PageHeaderComponent,
  ],
  imports: [
    MaterialModule,
    CommonModule
  ],
  exports:[
    PageHeaderComponent,
    MaterialModule
  ]
})
export class SharedModule { }
