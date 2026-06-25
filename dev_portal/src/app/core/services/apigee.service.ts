import { HttpClient, HttpHeaders, HttpRequest, HttpResponse } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { filter, map } from 'rxjs/operators';
import { ApiConfiguration } from '../api-configuration';
import { AuthHandler } from '../auth.handler';
import { BaseService } from '../base-service';
import { ApigeeProduct } from '../models/apigee_product';
import { StrictHttpResponse as __StrictHttpResponse } from '../strict-http-response';

@Injectable({
  providedIn: 'root'
})
export class ApigeeService extends BaseService {

  constructor(
    config: ApiConfiguration,
    http: HttpClient,
    authHandler: AuthHandler
  ) { 
    super(config,http,authHandler)
  }

  // for testing
  fetchPosts(limit=10):Promise<any>{
    return new Promise<any>(async (resolve, reject) => {
      await fetch(`https://jsonplaceholder.typicode.com/posts?_limit=${limit}`)
      .then(res => res.json())
      .then(data => {
        console.log(data)
        resolve(data)
      })
      .catch(err => {
        console.log(err)
        reject(err)
      })
    })
  }

  // for actual API
  private postListResponse(params: ListParams): Observable<__StrictHttpResponse<{count: number, next?: null | string, previous?: null | string, results: Array<ApigeeProduct>}>> {
    let __params = this.newParams()
    let __headers = new HttpHeaders()
    let __body: any = null;
    
    if (params.status != null) __params = __params.set('status', params.status.toString());
    if (params.search != null) __params = __params.set('search', params.search.toString());
    if (params.ordering != null) __params = __params.set('ordering', params.ordering.toString());
    if (params.offset != null) __params = __params.set('offset', params.offset.toString());
    if (params.limit != null) __params = __params.set('limit', params.limit.toString());
    
    let req = new HttpRequest<any>(
      'GET',
      this.rootUrl + `sc/developer/products/`,
      __body,
      {
        headers: __headers,
        params: __params,
        responseType: 'json'
      });
    return this.http.request<any>(req).pipe(
      filter(_r => _r instanceof HttpResponse),
      map((_r) => {
        console.log("DATA", _r)
  
        return _r as __StrictHttpResponse<{count: number, next?: null | string, previous?: null | string, results: Array<ApigeeProduct>}>;
      })
    );
  }
  
  getPostList(params: ListParams): Observable<{count: number, next?: null | string, previous?: null | string, results: Array<ApigeeProduct>}> {
    return this.postListResponse(params).pipe(
      map(_r => {
        console.log(_r)
        _r.body.results.map(result => {
          // manipulate data here accordingly
          return result
        })
        return _r.body as {count: number, next?: null | string, previous?: null | string, results: Array<ApigeeProduct>}
      })
    );
  }
}

export interface ListParams {
  status?: string;
  search?: string;
  ordering?: string;
  offset?: number;
  limit?: number;
}