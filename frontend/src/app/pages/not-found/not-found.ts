import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth.service';
import { EmptyState } from '../../shared/empty-state';

/** Shown for any URL that matches no route. */
@Component({
  selector: 'app-not-found',
  imports: [RouterLink, EmptyState],
  template: `
    <h1 i18n>Page not found</h1>
    <app-empty-state icon="compass" heading="There is nothing at this address" i18n-heading>
      <p i18n>The link may be mistyped, or the page may have moved.</p>
      <div actions style="display: contents">
        @if (auth.isLoggedIn()) {
          <a class="button" routerLink="/decks" i18n>Go to your decks</a>
          <a class="button secondary" routerLink="/dashboard" i18n>Dashboard</a>
        } @else {
          <a class="button" routerLink="/" i18n>Go to the home page</a>
          <a class="button secondary" routerLink="/login" i18n>Log in</a>
        }
      </div>
    </app-empty-state>
  `,
})
export class NotFound {
  protected readonly auth = inject(AuthService);
}
