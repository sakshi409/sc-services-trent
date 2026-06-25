import { DataSource, CollectionViewer } from '@angular/cdk/collections';
import { MatPaginator, MatSort, MatTableDataSource } from '@angular/material';
import { Observable, BehaviorSubject } from 'rxjs';
import { catchError, finalize, filter, map } from "rxjs/operators";
import { of } from "rxjs";

/**
 * Data source for the SimpleTable view. This class should
 * encapsulate all logic for fetching and manipulating the displayed data
 * (including sorting, pagination, and filtering).
 */

export class SimpleTableDataSource extends DataSource<any> {

  // private count: number;
  // private next?: string;
  // private previous?: string;
  // private displayedColumns: string[];

  public subject = new BehaviorSubject<any[]>([]);
  private loadingSubject = new BehaviorSubject<boolean>(false);
  public countSubject = new BehaviorSubject<string>('');
  public nextSubject = new BehaviorSubject<string>('');
  public previousSubject = new BehaviorSubject<string>('');
  public displayedColumnsSubject = new BehaviorSubject<string[]>([]);
  public loading$ = this.loadingSubject.asObservable();

  constructor(
    public dataService: any,
    public dataMethod: string,
    public paginator: MatPaginator,
    public sort: MatSort,
    private columnList,
    private dropColumnList,
    private actionList,
    private quickActionList,
    private mergedColumnList,
    private dataFilter,
    private typeFilter,
    private serviceUrl,
    private selectedList,
    private interactiveColumnList
  ) {
    super();
  }

  connect(collectionViewer: CollectionViewer): Observable<any> {
    return this.subject.asObservable();
  }

  getDisplayedColumns(): Observable<any> {
    return this.displayedColumnsSubject.asObservable();
  }

  getCount(): Observable<any> {
    return this.countSubject.asObservable();
  }

  getNext(): Observable<any> {
    return this.nextSubject.asObservable();
  }

  getPrevious(): Observable<any> {
    return this.previousSubject.asObservable();
  }

  disconnect(collectionViewer: CollectionViewer): void {
    this.subject.complete();
    this.loadingSubject.complete();
  }

  delay(ms: number) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  loadItems(search?: string,
    ordering?: string,
    offset?: number,
    limit?: number,
    dataFilter?: any,
    typeFilter?: any) {

    if (dataFilter) {
      this.dataFilter = dataFilter;
    }
    if (typeFilter) {
      this.typeFilter = typeFilter;
    }
    this.loadingSubject.next(true);
    // var getMethods = (obj) => Object.getOwnPropertyNames(obj).filter(item => typeof obj[item] === 'function')
    // var met = getMethods('datasetList')
    // this.delay(100);

    var getMethods = (obj) => {
      let properties = new Set()
      let currentObj = obj
      do {

        Object.getOwnPropertyNames(currentObj).map(item => properties.add(item))

      } while ((currentObj = Object.getPrototypeOf(currentObj)))
      return [...properties.keys()].filter((item:any) => typeof obj[item] === 'function' && item.endsWith("List"))
    }

    var methodName:any
    if (!this.dataMethod){
      var methodName:any = getMethods(this.dataService)[0]
    }
    else{
      methodName = this.dataMethod
    }
    
    var kwargs = Object.assign({ search, ordering, offset, limit, kwargs }, this.dataFilter);
    if (!this.serviceUrl) {
      this.dataService[methodName](kwargs).pipe(
        catchError(() => of([])),
        finalize(() => this.loadingSubject.next(false))
      ).subscribe(response => this.onSuccess(response));
    }
    else {
      var url = this.serviceUrl;
      this.dataService[methodName]({ search, ordering, offset, limit, url }).pipe(
        catchError(() => of([])),
        finalize(() => this.loadingSubject.next(false))
      ).subscribe(response => this.onSuccess(response));
    }

  }

  onSuccess(response: any) {
    var result = response
    // debugger;
    // //pivoting
    if (this.dataFilter) {
      result = response.filter(item => {
        for (const [key, value] of Object.entries(this.dataFilter)) {
          console.log(value)
          return item[key] == value;
        }

      })
    }
    // debugger;
    if (this.typeFilter) {
      result = response.filter(item => {
        for (const [key, value] of Object.entries(this.typeFilter)) {
          console.log(value)
          return item[key] != value;
        }
      })
    }

    this.subject.next(result);
    this.countSubject.next(response.length);
    this.nextSubject.next(response['next']);
    this.previousSubject.next(response['previous']);


    //remove columns if required
    if (!this.columnList || this.columnList.length == 0) {
      var columnList = response ? Object.keys(response[0]) : [];


      if (columnList.length > 0 && this.dropColumnList && this.dropColumnList.length > 0) {
        columnList = columnList.filter(f => !this.dropColumnList.includes(f));
      }

      //add action column if required
      if (this.actionList && this.actionList.length > 0) {
        columnList.push('action');
      }

      if (this.mergedColumnList && this.mergedColumnList.length > 0) {
        this.mergedColumnList.forEach(element => {
          columnList.push(element.title);
        });
      }


      if (this.interactiveColumnList && this.interactiveColumnList.length > 0) {
        this.interactiveColumnList.forEach(element => {
          columnList.push(element.title)
        });
      }


      if (this.quickActionList && this.quickActionList.length > 0) {
        columnList.push('actions');
      }

      this.displayedColumnsSubject.next(columnList);
    }
    else {
      if (!this.columnList.includes('action') && this.actionList && this.actionList.length > 0) {
        this.columnList.push('action');
      }

      if (this.mergedColumnList && this.mergedColumnList.length > 0) {
        this.mergedColumnList.forEach(element => {
          if (!this.columnList.includes(element.title)) {
            this.columnList.push(element.title);
          }
        });
      }

      if (this.interactiveColumnList && this.interactiveColumnList.length > 0) {
        this.interactiveColumnList.forEach(element => {
          if (!this.columnList.includes(element.title)) {
            this.columnList.push(element.title);
          }
        });
      }





      if (!this.columnList.includes('actions') && this.quickActionList && this.quickActionList.length > 0) {
        this.columnList.push('actions');
      }

      this.displayedColumnsSubject.next(this.columnList);
    }

  }

  loadPage(search?: string) {
    const offset = this.paginator.pageIndex * this.paginator.pageSize;
    var ordering = null;
    if (!this.sort.active || this.sort.direction === '') {
      ordering = null;
    }
    else {
      const direction = this.sort.direction === 'asc' ? '' : '-';
      const orderingField = this.sort.active
      ordering = direction + orderingField
    }
  }
  //   this.loadItems(
  //     search,
  //     ordering,
  //     offset,
  //     this.paginator.pageSize);
  // }
}
