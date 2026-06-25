import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { ApiListComponent } from '../api/api-list/api-list.component';
import { HomeLayoutComponent } from './home-layout/home-layout.component';

const routes: Routes = [
  {
    path: '',
    component: HomeLayoutComponent,
    children: [
      { path: '',   redirectTo: '/api', pathMatch: 'full' },
      {
        path: 'api',
        loadChildren: () => import('./../api/api.module').then(m => m.ApiModule),
      },
      {
        path: 'apps',
        loadChildren: () => import('./../apps/apps.module').then(m => m.AppsModule),
      },
      {
        path: 'settings',
        loadChildren: () => import('./../settings/settings.module').then(m => m.SettingsModule),
      },
    ]
  },
];

@NgModule({
  imports: [RouterModule.forChild(routes)],
  exports: [RouterModule]
})
export class HomeRoutingModule { }
