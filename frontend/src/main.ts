/// <reference types="@angular/localize" />

import { preferredLanguage, startLanguage } from './app/core/i18n';

// Translations must be loaded before the app's code runs: text marked with $localize at
// the top of a module is translated when the module is first evaluated.
startLanguage(preferredLanguage())
  .then(async () => {
    const [{ bootstrapApplication }, { appConfig }, { App }] = await Promise.all([
      import('@angular/platform-browser'),
      import('./app/app.config'),
      import('./app/app'),
    ]);
    await bootstrapApplication(App, appConfig);
  })
  .catch((err) => console.error(err));
