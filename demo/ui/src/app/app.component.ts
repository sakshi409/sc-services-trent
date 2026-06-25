import { Component } from '@angular/core';
import { MatIconRegistry } from '@angular/material';
import { DomSanitizer } from '@angular/platform-browser';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss']
})
export class AppComponent {
  title = 'cloud-firestore-test';

  constructor(private matIconRegistry: MatIconRegistry,
    private domSanitizer: DomSanitizer) {

      this.matIconRegistry.addSvgIcon(
        "check_circle",
        this.domSanitizer.bypassSecurityTrustResourceUrl(
          "assets/img/check_circle_black_24dp.svg"
        )
      );
      this.matIconRegistry.addSvgIcon(
        "cancel_circle",
        this.domSanitizer.bypassSecurityTrustResourceUrl(
          "assets/img/cancel_black_24dp.svg"
        )
      );
      this.matIconRegistry.addSvgIcon(
        "error_circle",
        this.domSanitizer.bypassSecurityTrustResourceUrl(
          "assets/img/error_outline_black_24dp.svg"
        )
      );
      this.matIconRegistry.addSvgIcon(
        "sync",
        this.domSanitizer.bypassSecurityTrustResourceUrl(
          "assets/img/sync_black_24dp.svg"
        )
      );
  }
}