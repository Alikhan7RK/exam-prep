import { Injectable, effect, inject, untracked } from '@angular/core';

import { ApiService } from './api.service';
import { AuthService } from './auth.service';
import { Language, activeLanguage, preferredLanguage, switchLanguage } from './i18n';

/**
 * Keeps the UI language with the account: after signing in, the language saved on the
 * account is used on this device too (the page reloads into it), and an account without
 * one is given the language this device already uses.
 */
@Injectable({ providedIn: 'root' })
export class LanguageSync {
  private readonly api = inject(ApiService);
  private readonly auth = inject(AuthService);

  /** Restarts the app in the new language; replaced in tests. */
  reload: () => void = () => location.reload();

  constructor() {
    effect(() => {
      if (this.auth.isLoggedIn()) {
        untracked(() => this.sync());
      }
    });
  }

  /** Failures are ignored: the device keeps its own language. */
  sync(): void {
    this.api.getSettings().subscribe({
      next: (settings) => {
        if (!settings.language) {
          this.api
            .updateSettings({ language: activeLanguage() })
            .subscribe({ error: () => undefined });
        } else if (settings.language !== preferredLanguage()) {
          switchLanguage(settings.language, this.reload);
        }
      },
      error: () => undefined,
    });
  }

  /** Switches the UI language, saving it on the account first when signed in. */
  change(language: Language): void {
    if (!this.auth.isLoggedIn()) {
      switchLanguage(language, this.reload);
      return;
    }
    const done = () => switchLanguage(language, this.reload);
    this.api.updateSettings({ language }).subscribe({ next: done, error: done });
  }
}
