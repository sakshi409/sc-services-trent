import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';

@Component({
  selector: 'app-contact',
  templateUrl: './contact.component.html',
  styleUrls: ['./contact.component.scss']
})
export class ContactComponent implements OnInit {

  constructor(private router: Router,
    private activatedRoute: ActivatedRoute,) { }
  successTitle = "Congratulations! Your loan has been approved."
  successSubtitle = "Our team will be in touch with you shortly. Thank you for applying with Hexa."
  failureTitle = "Thank you for considering Hexa."
  failureSubtile = "Sorry, We're unable to move forward with your application at this time."
  title = this.successTitle
  subtitle = this.successSubtitle
  ngOnInit() {
    this.activatedRoute
      .queryParams
      .subscribe(params => {
        console.log(params)
        // Navigating from Orders Page
        if (params && params.status && params.status == "failure") {
          this.title = this.failureTitle
          this.subtitle = this.failureSubtile
        }
        else if (params && params.status && params.status == "success") {
          this.title = this.successTitle
          this.subtitle = this.successSubtitle
        }
        else {
          this.navigate()
        }
      })
  }

  navigate(){
    this.router.navigate(["apply"])
  }

}
