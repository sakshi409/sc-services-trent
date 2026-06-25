import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { ApiConfiguration } from '../core/api-configuration';
import { AuthHandler } from '../core/auth.handler';
import { BaseService } from '../core/base-service';
import { environment } from 'src/environments/environment';
import { Observable } from 'rxjs';
import { StrictHttpResponse as __StrictHttpResponse } from '../core/strict-http-response';

@Injectable({
  providedIn: 'root'
})
export class ApiService extends BaseService{

  constructor(
    config: ApiConfiguration,
    http: HttpClient,
    authHandler: AuthHandler
  ) { 
    //override config
    config.rootUrl = environment.api_base_path;
    super(config,http,authHandler)
  }

  // private list(params: ListParams): Observable<__StrictHttpResponse<{count: number, next?: null | string, previous?: null | string, results: Array<Post>}>> {
  //   let __params = this.newParams()
  //   let __headers = new HttpHeaders()
  //   let __body: any = null;
    
  //   if (params.status != null) __params = __params.set('status', params.status.toString());
  //   if (params.search != null) __params = __params.set('search', params.search.toString());
  //   if (params.ordering != null) __params = __params.set('ordering', params.ordering.toString());
  //   if (params.offset != null) __params = __params.set('offset', params.offset.toString());
  //   if (params.limit != null) __params = __params.set('limit', params.limit.toString());
    
  //   let req = new HttpRequest<any>(
  //     'GET',
  //     this.rootUrl + `/posts/`,
  //     __body,
  //     {
  //       headers: __headers,
  //       params: __params,
  //       responseType: 'json'
  //     });
  //   return this.http.request<any>(req).pipe(
  //     filter(_r => _r instanceof HttpResponse),
  //     map((_r) => {
  //       console.log("DATA", _r)
  
  //       return _r as __StrictHttpResponse<{count: number, next?: null | string, previous?: null | string, results: Array<Post>}>;
  //     })
  //   );
  // }
}

export interface ListParams {
  status?: string;
  search?: string;
  ordering?: string;
  offset?: number;
  limit?: number;
}
