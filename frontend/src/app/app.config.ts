import { provideHttpClient, withInterceptors } from '@angular/common/http';
import {
  ApplicationConfig,
  LOCALE_ID,
  isDevMode,
  provideBrowserGlobalErrorListeners,
} from '@angular/core';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { provideServiceWorker } from '@angular/service-worker';

import { routes } from './app.routes';
import { authInterceptor } from './core/auth.interceptor';
import { activeLanguage } from './core/i18n';
import { serverWakeInterceptor } from './core/server-wake';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    // Dates and numbers follow the UI language chosen before bootstrap (see core/i18n.ts).
    { provide: LOCALE_ID, useFactory: activeLanguage },
    provideHttpClient(withInterceptors([serverWakeInterceptor, authInterceptor])),
    provideRouter(routes, withComponentInputBinding()),
    // Production builds only. ngsw-config.json caches the app's own static files;
    // API responses are never cached (there are no dataGroups).
    provideServiceWorker('ngsw-worker.js', {
      enabled: !isDevMode(),
      registrationStrategy: 'registerWhenStable:30000',
    }),
  ],
};
