import { Component, OnInit } from '@angular/core';
import { DomSanitizer } from '@angular/platform-browser';

@Component({
  selector: 'app-api-pricing',
  templateUrl: './api-pricing.component.html',
  styleUrls: ['./api-pricing.component.scss']
})
export class ApiPricingComponent implements OnInit {

  pricingTable: any;

  constructor(private sanitizer: DomSanitizer) { }

  ngOnInit(): void {
    this.pricingTable = this.sanitizer.bypassSecurityTrustHtml('<stripe-pricing-table pricing-table-id=\"prctbl_1LuL97HWtYuyBA3kkgDKVWry\"publishable-key=\"pk_test_51IG6sPHWtYuyBA3k5S2vEJEWyRBA1EKlE9vEZ1vRHRDv5wgfo5Zg7GoZ9HCKg65Xkif2IWdf6qnbfmymg01CtASF00o2OzPENR\"></stripe-pricing-table>')
  }

}
