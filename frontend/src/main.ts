/// <reference types="@angular/localize" />

import { bootstrapApplication } from '@angular/platform-browser';
import { appConfig } from './app/app.config';
import { App } from './app/app';
import { preferredLanguage, startLanguage } from './app/core/i18n';

// Translations must be loaded before any component is created.
startLanguage(preferredLanguage())
  .then(() => bootstrapApplication(App, appConfig))
  .catch((err) => console.error(err));
