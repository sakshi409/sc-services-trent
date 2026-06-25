import { Component, OnInit, ViewChild, AfterViewInit, ElementRef, Input, Output, EventEmitter } from '@angular/core';
import { MatPaginator, MatSort, MatRow, MatTableDataSource, Sort, MatSnackBar } from '@angular/material';
import { bindCallback, Observable, Subject } from 'rxjs';
import { SimpleTableDataSource } from './simple-table-datasource';
import { debounceTime, distinctUntilChanged, tap, takeUntil } from 'rxjs/operators';
import { merge } from "rxjs";
import { fromEvent } from 'rxjs';
import { AngularFireAuth } from '@angular/fire/auth';
// import { EmployeeService } from 'src/app/core/services';
// import { Order, OrderSubStatus } from 'src/app/core/models/order';
// import { HostService } from 'src/app/core/services/host.service';
import { environment } from 'src/environments/environment'
// import { Pivot } from '../../core/models/pivot'
import { trigger, state, style, transition, animate } from '@angular/animations';
@Component({
  selector: 'app-simple-table',
  templateUrl: './simple-table.component.html',
  styleUrls: ['./simple-table.component.scss'],
  animations: [
    trigger('detailExpand', [
      state('collapsed', style({ height: '0px', minHeight: '0', visibility: 'hidden' })),
      state('expanded', style({ height: '*', visibility: 'visible' })),
      transition('expanded <=> collapsed', animate('225ms cubic-bezier(0.4, 0.0, 0.2, 1)')),
    ]),
    trigger('newEventAnimation', [
      state('in', style({
        // opacity: 1,
        color: "black",
        // transform: 'translateX(0)'
      })),
      transition('void => *', [
        style({
          // opacity: 0,
          color: "red",
          // transform: 'translateX(-100px)'
        }),
        animate(500)
      ])
    ]),
    
  ]
})
export class SimpleTableComponent implements AfterViewInit, OnInit {
  @Input() dataService;
  @Input() dataMethod = null;
  @Input() dropColumnList;
  @Input() columnList;
  @Input() columnStyle;
  @Input() actionList;
  @Input() quickActionList;
  @Input() mergedColumnList;
  @Input() dataFilter;
  @Input() typeFilter;
  @Input() serviceUrl: string =   '';
  @Input() selectedList;
  @Input() loadToolbar = true;
  @Input() customSort = false;
  @Input() customGroupProperty;
  @Input() interactiveColumnList;
  //no records input
  @Input() noRecordMessage;
  @Input() noRecordIcon;

  //show header row
  @Input() showHeader: boolean = true;

  //show pointer cursor for clickable tables
  @Input() showPointer: boolean = false;
  @Input() disableSort: boolean = false
  @Input() expandableRow: boolean = false;
  @Output() rowEvent = new EventEmitter<any>();
  @Output() count = new EventEmitter<any>();
  dataSourceMatTable: MatTableDataSource<any>;
  dataSource: SimpleTableDataSource
  expandedElement =  null;
  private ENTITY_DATA = null;
  public count$: Observable<number>;
  public displayedColumns$: Observable<string[]>;
  public tableWidth;
  private ngUnsubscribe = new Subject();

  @ViewChild(MatPaginator, { static: false }) paginator: MatPaginator;
  @ViewChild(MatSort, { static: false }) sort: MatSort;
  @ViewChild('input', { static: false }) input: ElementRef


  @ViewChild(MatSort, { static: false }) set matSort(ms: MatSort) {
    this.sort = ms;
    this.setDataSourceAttributes();
  }

  @ViewChild(MatPaginator, { static: false }) set matPaginator(mp: MatPaginator) {
    this.paginator = mp;
    this.setDataSourceAttributes();
  }

  setDataSourceAttributes() {
    this.dataSource.paginator = this.paginator;
    this.dataSource.sort = this.sort;

    this.dataSourceMatTable.paginator = this.paginator;
    // this.dataSourceMatTable.sort = this.sort;

    //TODO: only if custom Sort is active
    // if(this.customSort){
    //   const sortState: Sort = {active: 'custom_sort', direction: 'asc'};
    //   this.sort.active = sortState.active;
    //   this.sort.direction = sortState.direction;
    // }

  }

  rowClickEvent(row: MatRow, source) {
    console.log(row, source)

    if (row && source == null && this.expandableRow){
      if (this.expandedElement === row){
        this.expandedElement = null
      }
      else {
        this.expandedElement = row
      }
      return
    }

    this.rowEvent.emit({ row: row, source: source });

  }
  // dropDownClick(row: Order, source) {
  //   if (source.value == "complete") {
  //     if (row.amount && !row.paid) {
  //       this.showSnackBar('Cannot complete order until paid')
  //       source.value = row.sub_status
  //       return
  //     }
  //   }
  //   this.rowEvent.emit({ row: row, source: source });

  // }
  currentEmployee: any;

  constructor(
    private af: AngularFireAuth,
    // private employeeService: EmployeeService,
    private snackBar: MatSnackBar,
    // private hostService: HostService,
  ) {
  }

  ngOnInit() {
    // paginator: document.getElementById('paginator');
  //  console.log(this.hostService.getHostname())
    // this.employeeService.employeeById(this.af.auth.currentUser.uid)
    //   .subscribe(user => {
    //     this.currentEmployee = user;
    //   })
    this.dataSource = new SimpleTableDataSource(this.dataService,
      this.dataMethod,
      this.paginator,
      this.sort,
      this.columnList,
      this.dropColumnList,
      this.actionList,
      this.quickActionList,
      this.mergedColumnList,
      this.dataFilter,
      this.typeFilter,
      this.serviceUrl,
      this.selectedList,
      this.interactiveColumnList);
    this.dataSource.loadItems(null, null, 0, 20);
    this.displayedColumns$ = this.dataSource.getDisplayedColumns();

    this.dataSource.subject
      .pipe(takeUntil(this.ngUnsubscribe))
      .subscribe(response => {
        // console.log(response)
        if (this.customGroupProperty) {
          response = this.createGroups(response)
        }

        this.dataSourceMatTable = new MatTableDataSource(response);
        this.dataSourceMatTable.sort = this.sort;

        // this.dataSourceMatTable.filterPredicate = function(data, filter: string): boolean {
        //   console.log('here', data)
        //   return data.first_name.toLowerCase().includes(filter) || data.first_name.toLowerCase().includes(filter) || data.first_name.toLowerCase().includes(filter) || data.email.toLowerCase().includes(filter)
        // };
        this.dataSourceMatTable.filterPredicate =
          (data, filters: string) => {
            const matchFilter = [];
            const filterArray = filters.split(',');
            const columns = []
            this.displayedColumns$.source['value'].forEach(element => {
              if (data[element]) {
                columns.push(data[element])
              }
            });
            //const columns = [data.first_name, data.last_name, data.phone_number, data.email];
            // Or if you don't want to specify specifics columns =>
            // const columns = (<any>Object).values(data);

            //Main loop
            filterArray.forEach(filter => {
              const customFilter = [];
              columns.forEach(column => {
                  customFilter.push(typeof (column) === 'string' &&  column.toLowerCase().includes(filter))
              });
              matchFilter.push(customFilter.some(Boolean)); // OR
            });
            return matchFilter.every(Boolean); // AND
          }
        // setTimeout(() => {
        //   this.dataSourceMatTable.sort = this.sort;
        // }, 10000);
      }
      );

    //dynamic width
    this.displayedColumns$.subscribe(item => {
      if (item.length > 10) {
        this.tableWidth = 200 * item.length;
      }
    })
    this.count$ = this.dataSource.getCount();
    this.count$.subscribe(res => {
      if (res) {
        this.count.emit(res)
      }
    })
  }

  refresh() {
    this.dataSource.loadItems(null, null, 0, 20, this.dataFilter, this.typeFilter);
  }
  showSnackBar(name): void {
    this.snackBar.open(name, 'OK');
  }

  ngAfterViewInit() {
    // reset the paginator after sorting
    // this.sort.sortChange.subscribe(() => this.paginator.pageIndex = 0);
    // //server-side Pagination and Sorting
    // merge(this.sort.sortChange, this.paginator.page)
    //   .pipe(
    //     tap(() => this.dataSource.loadPage())
    //   )
    //   .subscribe();


    // client-side search
    // if (this.loadToolbar) {
    //   fromEvent(this.input.nativeElement, 'keyup')
    //     .pipe(
    //       debounceTime(250),
    //       distinctUntilChanged(),
    //       tap(() => {
    //         var filterValue = this.input.nativeElement.value.trim(); // Remove whitespace
    //         filterValue = filterValue.toLowerCase(); // Datasource defaults to lowercase matches
    //         this.dataSourceMatTable.filter = filterValue;
    //         // this.paginator.pageIndex = 0;
    //         // this.dataSource.loadPage(this.input.nativeElement.value);
    //       })
    //     )
    //     .subscribe();
    // }
    window.setTimeout(()=>{
      for (let index = 0; index < this.columnList.length; index++) {
        const column = this.columnList[index];
        let className = '.mat-column-' + column
        let myClass = document.querySelector(className)
        if (myClass && this.columnStyle && column in this.columnStyle) {
          let styleValue = this.columnStyle[column]
          myClass.setAttribute('style', styleValue)
        }
      }
    }, 3000)

  }
  isSelected(row: any) {
    // selectedList provides the IDs from the component
    if (row) {
      if (this.selectedList && Object.keys(this.selectedList).length) {
        const index = this.selectedList.indexOf(row.id);
        if (index > -1) {
          return true;
        } else {
          return false;
        }
      }
    }
  }

  getType(val: any) {
    return typeof val
  }

  getAddress(item): string {
    if (item.address_line_2) {
      return item.address_line_1 + ', ' + item.address_line_2 + ', ' + item.city + ', ' + item.state + ' - ' + item.zip_code
    }
    else {
      return item.address_line_1 + ', ' + item.city + ', ' + item.state + ' - ' + item.zip_code
    }

  }
  getDate(item): any {
    if (item) {
      return new Date(item);
    }
    return null;

  }
  getPhoneMask(phoneNumber) {
    const regex = /[+ -]/g
    if (phoneNumber) {
      const phoneLength = phoneNumber.replace(regex, '')
      if (phoneLength.length == 12) {
        return "+00 (000) 000 0000"
      }
    }
    return "+0 (000) 000 0000"
  }

  createGroups(data) {
    const groupData = []
    const groupKeys = []
    data.forEach(element => {
      if (!groupKeys.includes(element[this.customGroupProperty])) {
        groupKeys.push(element[this.customGroupProperty])
        const obj = { name: element[this.customGroupProperty], isGroupBy: true }
        groupData.push(obj)
        groupData.push(element)
      }
      else {
        groupData.push(element)
      }
    });
    return groupData
  }

  isGroup(index, item): boolean {
    return item.isGroupBy;
  }

  // getSubStatusString(sub_status: OrderSubStatus) {
  //   if (sub_status === OrderSubStatus.RECEIVED) {
  //     return "New Order";
  //   }
  //   else {
  //     return sub_status;
  //   }
  // }
  getState(item){
    return item.toString().length >= 20 ? item.toString().substring(0,17) + '...': item.toString();
  }

  ngOnDestroy() {
    this.ngUnsubscribe.next(true)
    this.ngUnsubscribe.complete()
  }
  getValue(item){
    if(item != '-'){
     return item + '%'
    }
    return item
    }
    getAmount(item){
      if(item != '-'){
       return '$' + item 
      }
      return item
      }
      /* To copy Text from Textbox */
  copyInputMessage(val: string){
    // inputElement.select();
    // document.execCommand('copy');
    // inputElement.setSelectionRange(0, 0);
    // let url = `${this.hostService.getHostname()}/store/${val}`
    this.showSnackBar('Publishable link copied')
    let url = ""
    const selBox = document.createElement('textarea');
    selBox.style.position = 'fixed';
    selBox.style.left = '0';
    selBox.style.top = '0';
    selBox.style.opacity = '0';
    selBox.value = url;
    document.body.appendChild(selBox);
    selBox.focus();
    selBox.select();
    document.execCommand('copy');
    document.body.removeChild(selBox);
  }
}
