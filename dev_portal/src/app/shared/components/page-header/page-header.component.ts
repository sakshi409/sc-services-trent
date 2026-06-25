import { Component, Input, OnInit } from '@angular/core';

@Component({
  selector: 'app-page-header',
  templateUrl: './page-header.component.html',
  styleUrls: ['./page-header.component.scss']
})
export class PageHeaderComponent implements OnInit {
  @Input() title: string = "Lorem ipsum";
  @Input() mode: PageHeaderMode = PageHeaderMode.default;
  @Input() previousPageRoute: string = "";
  @Input() buttonTitle: string = "Subscribe";

  pageHeaderModes = PageHeaderMode;

  constructor() { }

  ngOnInit(): void {
  }

}

export enum PageHeaderMode{
  default = 1,
  detail
}
