import { Component } from '@angular/core';
import { MatIconRegistry } from '@angular/material/icon';
import { DomSanitizer } from '@angular/platform-browser';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss']
})
export class AppComponent {
  title = 'sc-app';
  constructor(
    private matIconRegistry: MatIconRegistry, 
    private domSanitizer: DomSanitizer,
  ){
    this.matIconRegistry.addSvgIcon(
      "check_circle",
      this.domSanitizer.bypassSecurityTrustResourceUrl("assets/icons/check_circle.svg")
    );
    this.matIconRegistry.addSvgIcon(
      "autorenew",
      this.domSanitizer.bypassSecurityTrustResourceUrl("assets/icons/autorenew.svg")
    );
  }
}
