import { Component, OnInit } from '@angular/core';
import { PageHeaderMode } from 'src/app/shared/components/page-header/page-header.component';

@Component({
  selector: 'app-api-detail',
  templateUrl: './api-detail.component.html',
  styleUrls: ['./api-detail.component.scss']
})
export class ApiDetailComponent implements OnInit {
  pageHeaderModes = PageHeaderMode;
  
  constructor() { }

  ngOnInit(): void {
  }

}
