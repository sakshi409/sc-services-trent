import { Component, OnInit } from '@angular/core';
import { Post } from 'src/app/core/models';
// import { SampleDataService } from 'src/app/core/services/apigee.service';

@Component({
  selector: 'app-hello-world',
  templateUrl: './hello-world.component.html',
  styleUrls: ['./hello-world.component.scss']
})
export class HelloWorldComponent implements OnInit {

  constructor(
  ) { }

  blogPosts:Post[] = [];

  ngOnInit(): void {
    // this.sampleDataService.fetchPosts(5)
    // .then(res => {
    //   this.blogPosts = res
    // })
  }

}
