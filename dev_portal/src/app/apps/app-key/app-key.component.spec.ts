import { ComponentFixture, TestBed } from '@angular/core/testing';

import { AppKeyComponent } from './app-key.component';

describe('AppKeyComponent', () => {
  let component: AppKeyComponent;
  let fixture: ComponentFixture<AppKeyComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [ AppKeyComponent ]
    })
    .compileComponents();

    fixture = TestBed.createComponent(AppKeyComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
