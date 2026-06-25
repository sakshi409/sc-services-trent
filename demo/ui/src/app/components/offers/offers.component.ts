import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';

@Component({
  selector: 'app-offers',
  templateUrl: './offers.component.html',
  styleUrls: ['./offers.component.scss']
})
export class OffersComponent implements OnInit {

  offers = [
    { loan_amount: 15000, apr: 12.99, term: 12, monthly_payment: 1339.69, total_payment: 16076.27, total_interest: 1076.27 },
    { loan_amount: 18000, apr: 18.99, term: 24, monthly_payment: 907.27, total_payment: 21774.42, total_interest: 3774.42 },
    { loan_amount: 20000, apr: 24.99, term: 48, monthly_payment: 663.03, total_payment: 31825.49, total_interest: 11825.49 }
  ]

  constructor(private router: Router,
    private activatedRoute: ActivatedRoute,) { }

  ngOnInit() {
    this.activatedRoute
      .queryParams
      .subscribe(params => {
        console.log(params)
        // Navigating from Orders Page
        // if (params && params.loan_amount) {
        //   this.offers[0].loan_amount = params.loan_amount 
        //   this.offers[1].loan_amount = parseInt(`${params.loan_amount * 1.2}`)
        //   this.offers[2].loan_amount = parseInt(`${params.loan_amount * 1.3}`)

        // }
        // else {
        //   this.goBack()
        // }
      })
  }

  navigate(){
    this.router.navigate(["contact"], { queryParams: { status: "success" }, skipLocationChange: true })
  }

  goBack(){
    this.router.navigate(["apply"])
  }
}
