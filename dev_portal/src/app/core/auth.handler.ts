import { Injectable } from '@angular/core';
import {
  HttpRequest,
  HttpHandler,
  HttpEvent,
  HttpInterceptor
} from '@angular/common/http';
import { from, Observable } from 'rxjs';
import { switchMap } from 'rxjs/operators';;
import { AuthService } from './services/auth.service';

@Injectable()
export class AuthHandler extends HttpHandler {
    constructor(
        public  authService: AuthService,  // custom service providing the auth token
        public  next: HttpHandler   // injects the "default" handler -> HttpInterceptingHandler
    ) {
        super();
    }

    /** @override */ handle(request: HttpRequest<any>): Observable<HttpEvent<any>> {
        return from(this.authService.getToken())
          .pipe(
            switchMap((token: any) => {
                const headers = request.headers
                        .set('Authorization', 'Bearer ' + token)
                const requestClone = request.clone({
                  headers 
                });
              console.log("cloned Request", requestClone)
              return this.next.handle(requestClone);
            })
          );
	
    }
}