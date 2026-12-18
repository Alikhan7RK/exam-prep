import { Injectable, effect, inject, untracked } from '@angular/core';

import { ApiService } from './api.service';
import { AuthService } from './auth.service';
import { browserTimeZone } from './browser-time-zone';

/**
 * Gives a signed-in user without a saved time zone the browser's one, so their
 * study days (streaks, goal, heatmap) start at their own midnight.
 */
@Injectable({ providedIn: 'root' })
export class TimezoneSync {
  private readonly api = inject(ApiService);
  private readonly auth = inject(AuthService);

  constructor() {
    effect(() => {
      if (this.auth.isLoggedIn()) {
        untracked(() => this.sync());
      }
    });
  }

  /** Save the browser's time zone if the user has none yet; failures are ignored. */
  sync(): void {
    const zone = browserTimeZone();
    if (!zone) {
      return;
    }
    this.api.getSettings().subscribe({
      next: (settings) => {
        if (!settings.timezone) {
          this.api.updateSettings({ timezone: zone }).subscribe({ error: () => undefined });
        }
      },
      error: () => undefined,
    });
  }
}
