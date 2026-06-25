import { Injectable } from '@angular/core';
import {httpsCallable, getFunctions} from 'firebase/functions';
import { getApp } from '@angular/fire/app';

@Injectable({
  providedIn: 'root'
})
export class CloudFunctionsService {

  private cloudFunctionInstance = getFunctions(getApp())

  constructor() { }

  useHttpCallable(payload: any, func_name: string, headers?: any) {
    const data = headers ? { payload, headers } : { payload }
    console.log(data);
    var cloudFunctionCall = httpsCallable(this.cloudFunctionInstance,func_name);
    return cloudFunctionCall(data)
        .then((res:any) => {
            console.log(res)
            return res.data
        })
        .catch((err:any) => {
            console.log(err)
            return err;
        })
  }

}
