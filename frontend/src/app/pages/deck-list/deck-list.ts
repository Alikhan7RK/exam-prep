import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Deck } from '../../core/models';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { Loading } from '../../shared/loading';

@Component({
  selector: 'app-deck-list',
  imports: [RouterLink, DatePipe, Loading, ErrorMessage],
  templateUrl: './deck-list.html',
  styleUrl: './deck-list.css',
})
export class DeckList {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  /** Bound from the `?tag=` query parameter: only decks with this tag are listed. */
  readonly tag = input<string>();

  protected readonly decks = signal<Deck[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal('');
  protected readonly importing = signal(false);
  protected readonly importError = signal('');
  protected readonly query = signal('');
  protected readonly sort = signal<'newest' | 'title' | 'cards'>('newest');

  /** Decks matching the search box (title or description), in the chosen order. */
  protected readonly visibleDecks = computed(() => {
    const q = this.query().trim().toLowerCase();
    const matches = this.decks().filter(
      (d) => !q || d.title.toLowerCase().includes(q) || d.description.toLowerCase().includes(q),
    );
    switch (this.sort()) {
      case 'title':
        return [...matches].sort((a, b) => a.title.localeCompare(b.title));
      case 'cards':
        return [...matches].sort((a, b) => b.card_count - a.card_count);
      default:
        return matches; // the API already returns newest first
    }
  });

  protected importFile(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;
    this.importing.set(true);
    this.importError.set('');
    this.api.importDeck(file).subscribe({
      next: (deck) => this.router.navigate(['/decks', deck.id]),
      error: (err) => {
        this.importing.set(false);
        this.importError.set(
          err.error?.file?.[0] ?? httpErrorMessage(err, 'Could not import this file.'),
        );
      },
    });
  }

  constructor() {
    // Load on start and again whenever the tag filter in the URL changes.
    effect(() => {
      this.tag();
      untracked(() => this.load());
    });
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getDecks(this.tag() ?? '').subscribe({
      next: (decks) => {
        this.decks.set(decks);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(httpErrorMessage(err, 'Could not load your decks.'));
        this.loading.set(false);
      },
    });
  }
}
