import { Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { Title } from '@angular/platform-browser';
import { Router, RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { SharedDeck } from '../../core/models';
import { EmptyState } from '../../shared/empty-state';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { ClozeText } from '../../shared/cloze-text';
import { Icon } from '../../shared/icon';
import { Loading } from '../../shared/loading';

/** /share/<slug>: a deck someone shared, read-only, with "Copy to my decks". */
@Component({
  selector: 'app-shared-deck',
  imports: [ClozeText, RouterLink, Loading, ErrorMessage, EmptyState, Icon],
  templateUrl: './shared-deck.html',
  styleUrl: './shared-deck.css',
})
export class SharedDeckPage {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  private readonly title = inject(Title);
  protected readonly auth = inject(AuthService);

  /** Bound from the `:slug` route parameter. */
  readonly slug = input.required<string>();

  protected readonly deck = signal<SharedDeck | null>(null);
  protected readonly loading = signal(true);
  protected readonly notFound = signal(false);
  protected readonly error = signal('');
  protected readonly copying = signal(false);
  protected readonly copyError = signal('');

  /** Where login and register send the visitor back to. */
  protected readonly here = computed(() => ({ returnUrl: `/share/${this.slug()}` }));

  constructor() {
    effect(() => {
      this.slug();
      untracked(() => this.load());
    });
    effect(() => {
      const deck = this.deck();
      if (deck) this.title.setTitle(`${deck.title} · shared deck · exam-prep`);
    });
  }

  protected load(): void {
    this.loading.set(true);
    this.notFound.set(false);
    this.error.set('');
    this.api.getSharedDeck(this.slug()).subscribe({
      next: (deck) => {
        this.deck.set(deck);
        this.loading.set(false);
      },
      error: (err) => {
        if (err.status === 404) this.notFound.set(true);
        else this.error.set(httpErrorMessage(err, $localize`Could not load this deck.`));
        this.loading.set(false);
      },
    });
  }

  protected copy(): void {
    this.copying.set(true);
    this.copyError.set('');
    this.api.copySharedDeck(this.slug()).subscribe({
      next: (copy) => this.router.navigate(['/decks', copy.id]),
      error: (err) => {
        this.copying.set(false);
        this.copyError.set(
          err.status === 404
            ? $localize`This deck is no longer shared.`
            : httpErrorMessage(err, $localize`Could not copy this deck.`),
        );
      },
    });
  }
}
