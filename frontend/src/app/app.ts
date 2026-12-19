import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { Navbar } from './components/navbar/navbar';
import { WakeNotice } from './components/wake-notice/wake-notice';
import { TimezoneSync } from './core/timezone-sync';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, Navbar, WakeNotice],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  constructor() {
    inject(TimezoneSync); // saves the browser's time zone for new users
  }
}
