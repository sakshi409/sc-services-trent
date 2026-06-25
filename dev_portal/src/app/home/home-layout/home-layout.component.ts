import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from 'src/app/core/services/auth.service';
import { CustomerService } from 'src/app/core/services/customer.service';

@Component({
  selector: 'app-home-layout',
  templateUrl: './home-layout.component.html',
  styleUrls: ['./home-layout.component.scss']
})
export class HomeLayoutComponent implements OnInit {

  constructor(private authService: AuthService,
    private router: Router,
    private customerService: CustomerService) { }

  ngOnInit(): void {
    console.log(this.customerService.customer)
  }

  logout(){
    this.authService.logout()
  }

  profile(){
    this.router.navigate(['/profile'])
  }

}
