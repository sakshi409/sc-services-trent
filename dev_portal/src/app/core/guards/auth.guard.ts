import { Injectable } from '@angular/core';
import { CanActivate, ActivatedRouteSnapshot, RouterStateSnapshot, Router, CanActivateChild } from '@angular/router';
import { Observable } from 'rxjs';
import { AuthService } from '../services/auth.service';
import { take, map, takeUntil } from 'rxjs/operators';
import { CustomerService } from '../services/customer.service';
import { WindowService } from '../services/window.service';

@Injectable({
  providedIn: 'root'
})
export class AuthGuard implements CanActivate {
  windowRef: any;
  constructor(private authService: AuthService,
    private windowService: WindowService,
    private router: Router, private customerService: CustomerService) { this.windowRef = this.windowService.window; };
  canActivate(
    next: ActivatedRouteSnapshot,
    state: RouterStateSnapshot): Observable<boolean> | Promise<boolean> | boolean {
    return this.authService.user.
      pipe(
        map(async (user: any) => {
          if (user) {
            if (this.customerService.customer) {
              return true
            }
            else {
              const res = await this.customerService.customerByIdPromise(user.uid)
                if(res){
                  return true;
                }
                this.router.navigate(['/auth/account_details']);
                return false;
            }
          }
          this.router.navigate(['/auth']);
          return false;
        }))

  }

  // canActivateChild(route: ActivatedRouteSnapshot, state: RouterStateSnapshot):Promise<boolean> {
  //   return this.authService.user.
  //     pipe(
  //       map((user: any) => {
  //         if(!this.windowRef.confirmationResult){
  //         this.router.navigate(['/auth']);
  //         }
  //         return true
  //       }))
  // }
}
