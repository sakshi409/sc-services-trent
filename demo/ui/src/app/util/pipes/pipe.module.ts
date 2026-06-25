import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';

import { ReplacePipe } from './replace.pipe';
import { FilterPipe } from './item.filter.pipe';

@NgModule({
  imports: [
    CommonModule,
  ],
  declarations: [ReplacePipe, FilterPipe],
  exports: [ReplacePipe, FilterPipe]
})
export class PipeModule { }