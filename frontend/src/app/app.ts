import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { Navbar } from './components/navbar/navbar';
import { WakeNotice } from './components/wake-notice/wake-notice';
import { LanguageSync } from './core/language-sync';
import { TimezoneSync } from './core/timezone-sync';
import { ShortcutHelp } from './shared/shortcut-help';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, Navbar, WakeNotice, ShortcutHelp],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  constructor() {
    inject(TimezoneSync); // saves the browser's time zone for new users
    inject(LanguageSync); // keeps the UI language with the account
  }
}
