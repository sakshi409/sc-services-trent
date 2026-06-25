import { Component, OnInit } from '@angular/core';
import { ApigeeProduct } from 'src/app/core/models/apigee_product';
import { ApigeeService } from 'src/app/core/services/apigee.service';
import { Subject } from 'rxjs';
import { debounceTime, distinctUntilChanged } from 'rxjs/operators';

@Component({
  selector: 'app-api-list',
  templateUrl: './api-list.component.html',
  styleUrls: ['./api-list.component.scss']
})
export class ApiListComponent implements OnInit {

  results: ApigeeProduct[] = []
  apis: ApigeeProduct[] = []
  modelChanged: Subject<string> = new Subject<string>();
  searchText: string = ""
  constructor(private apigeeService: ApigeeService) { }

  ngOnInit(): void {
    this.apigeeService.getPostList({})
      .subscribe(res => {
        if (res.results){
          this.results = res.results
          this.apis = res.results
        }
      })

      this.modelChanged
      .pipe(debounceTime(300)) // wait 300ms after the last event before emitting last event
      .pipe(distinctUntilChanged()) // only emit if value is different from previous value
			.subscribe(model => this.searchApi(model));
  }

  searchApi(event: string){
    const temp = this.results.filter((api: ApigeeProduct )=> {
      if (api.name && event){
        const lowercase_name:string = api.name.toLowerCase()
        if (lowercase_name.startsWith(event.toLowerCase())){
          return api
        }
        else {
          return null
        }
      }
      else {
        return api
      }
    })
    this.apis = temp
    
  }

  changed(text: string) {
		this.modelChanged.next(text);
	}

}
