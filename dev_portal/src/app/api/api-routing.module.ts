import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { ApiDetailComponent } from './api-detail/api-detail.component';
import { ApiListComponent } from './api-list/api-list.component';

const routes: Routes = [
  {
    path: '',
    // component: ApiListComponent,
    children: [
      {
        path: '',
        component: ApiListComponent
      },
      {
        path: 'detail',
        component: ApiDetailComponent
      },
    ]
  }
];

@NgModule({
  imports: [RouterModule.forChild(routes)],
  exports: [RouterModule]
})
export class ApiRoutingModule { }
