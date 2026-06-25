import { Component, OnInit } from '@angular/core';
import { PageHeaderMode } from 'src/app/shared/components/page-header/page-header.component';

@Component({
  selector: 'app-app-detail',
  templateUrl: './app-detail.component.html',
  styleUrls: ['./app-detail.component.scss']
})
export class AppDetailComponent implements OnInit {
  pageHeaderModes = PageHeaderMode;
  constructor() { }

  ngOnInit(): void {
  }

}
