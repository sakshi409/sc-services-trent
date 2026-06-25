import { Component, OnInit } from '@angular/core';
import { ResultsService } from '../../services/results.service';
import { trigger, state, style, transition, animate } from '@angular/animations';

interface maxmind {
  id?: string;
  created_at?: Date;
  flag?: Boolean;
}
@Component({
  selector: 'app-home',
  templateUrl: './home.component.html',
  styleUrls: ['./home.component.scss']
})


export class HomeComponent implements OnInit {
  state='normal'
  columnList = [
    'application#',
    'ssn', 
    'loan_application_date',
    'execution_date',
    '__dq_phone_rule_outcome__', 
    '__dq_dti_rule_outcome__',
    '__dq_phone_graph_outcome__',
    '__dq_ip_graph_outcome__',
    '__dq_cookie_graph_outcome__',
    '__dq_device_id_graph_outcome__',
    ];
  constructor(public resultsService: ResultsService) { }
  ngOnInit() {

    // this.rule2Service.rule2List().subscribe(res => {
    //   console.log(res)
    // })
  }

}