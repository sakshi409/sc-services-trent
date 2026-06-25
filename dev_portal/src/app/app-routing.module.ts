import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { HelloWorldComponent } from './components/hello-world/hello-world.component';
import { AuthGuard } from 'src/app/core/guards/auth.guard';
// import { SettingsComponent } from './settings/settings/settings.component';

const routes: Routes = [
  {
    path: 'auth',
    loadChildren: () => import('./components/auth/auth.module').then(m => m.AuthModule),
  },
  // {
  //   path: '',
  //   component: HelloWorldComponent,
  // },
  {
    path: '',
    // component: HomeComponent,
    loadChildren: () => import('./home/home.module').then(m => m.HomeModule),
    canActivate:[AuthGuard],
  },
  // {
  //   path: 'profile',
  //   component: SettingsComponent,
  //   canActivate:[AuthGuard],
  // }
];

@NgModule({
  imports: [RouterModule.forRoot(routes)],
  exports: [RouterModule]
})
export class AppRoutingModule { }
