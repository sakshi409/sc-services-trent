import { Component, Input, OnInit } from '@angular/core';
import { ApigeeProduct } from 'src/app/core/models/apigee_product';

@Component({
  selector: 'app-api-card',
  templateUrl: './api-card.component.html',
  styleUrls: ['./api-card.component.scss']
})
export class ApiCardComponent implements OnInit {
  @Input() data: ApigeeProduct = {}
  constructor() { }

  ngOnInit(): void {
  }

}
