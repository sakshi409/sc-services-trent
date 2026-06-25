import { Injectable, ApplicationRef } from '@angular/core';
import { Overlay, OverlayRef } from '@angular/cdk/overlay';
import { ProgressContainerComponent } from 'src/app/components/progress-container/progress-container.component';
import { ComponentPortal } from '@angular/cdk/portal';

@Injectable({
  providedIn: 'root'
})


export class SpinnerService {
  result: ProgressRef = { overlayRef: null };

  constructor(private ref: ApplicationRef,
    private overlay: Overlay,) {

    this.result.overlayRef = this.overlay.create({
      positionStrategy: this.overlay.position().global().centerHorizontally().centerVertically(),
      hasBackdrop: true
    })
  }

  createSpinner() {
    this.result.overlayRef.attach(new ComponentPortal(ProgressContainerComponent));
  }

  DestroySpinner() {
    if (this.result.overlayRef) {
      this.result.overlayRef.detach();
    }
  }
 
}
export declare type ProgressRef = { overlayRef: OverlayRef };