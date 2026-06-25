import { Component, OnInit } from '@angular/core';
import { EventsService } from 'src/app/services/events.service';

@Component({
  selector: 'app-events',
  templateUrl: './events.component.html',
  styleUrls: ['./events.component.scss']
})
export class EventsComponent implements OnInit {
  columnList = ['ssn', 'name', 'email', 'phone_number',  'annual_income', 'loan_amount',];
  toolButtons = [
    {
      text: "SYNC",
      icon: "sync",
      type: "mini-fab",
      // class: "primary-button",
    },
  ];
  dataMethod = "getPulsarEvents"
  loadComplete:boolean = false
  constructor(public eventsService: EventsService) { }

  ngOnInit() {
    this.fetch() 
  }

 fetch(){
  this.eventsService.getData()
 } 

}
