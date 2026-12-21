import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Deck } from '../../core/models';
import { EmptyState } from '../../shared/empty-state';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { Icon } from '../../shared/icon';

const SEARCH_DELAY_MS = 300;
const ACCENTS = ['ink', 'marker', 'due', 'miss', 'leaf'] as const;

@Component({
  selector: 'app-deck-list',
  imports: [RouterLink, DatePipe, ErrorMessage, EmptyState, Icon],
  templateUrl: './deck-list.html',
  styleUrl: './deck-list.css',
})
export class DeckList {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  /** Bound from the `?tag=` query parameter: only decks with this tag are listed. */
  readonly tag = input<string>();

  /** Title widths (%) of the placeholder cards shown while the first page loads. */
  protected readonly skeletonTitles = [72, 54, 64, 46, 60, 50];

  protected readonly decks = signal<Deck[]>([]);
  /** Number of decks on the server (for this filter), and the next page to load. */
  protected readonly total = signal(0);
  protected readonly nextPage = signal<number | null>(null);
  protected readonly loadingMore = signal(false);
  protected readonly loadMoreError = signal('');
  protected readonly loading = signal(true);
  protected readonly error = signal('');
  protected readonly importing = signal(false);
  protected readonly importError = signal('');
  /** Text in the search box, and the search sent to the server (after a short pause). */
  protected readonly query = signal('');
  protected readonly search = signal('');
  /** True while a new search or filter is loading and older results are still shown. */
  protected readonly searching = signal(false);
  private requestId = 0;
  protected readonly sort = signal<'newest' | 'title' | 'cards' | 'due'>('newest');

  /** The loaded decks (already filtered by the server) in the chosen order. */
  protected readonly visibleDecks = computed(() => {
    const matches = this.decks();
    switch (this.sort()) {
      case 'title':
        return [...matches].sort((a, b) => a.title.localeCompare(b.title));
      case 'cards':
        return [...matches].sort((a, b) => b.card_count - a.card_count);
      case 'due':
        // Ties keep the newest-first order the API returned (sort is stable).
        return [...matches].sort((a, b) => b.due_count - a.due_count);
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
          err.error?.file?.[0] ?? httpErrorMessage(err, $localize`Could not import this file.`),
        );
      },
    });
  }

  constructor() {
    // Send the search to the server once typing pauses.
    effect((onCleanup) => {
      const text = this.query();
      const timer = setTimeout(() => this.search.set(text.trim()), SEARCH_DELAY_MS);
      onCleanup(() => clearTimeout(timer));
    });
    // Load on start and again whenever the tag filter in the URL or the search changes.
    effect(() => {
      this.tag();
      this.search();
      untracked(() => this.load());
    });
  }

  protected tagLabel(name: string): string {
    return $localize`Show decks tagged ${name}:tag:`;
  }

  protected clearSearch(): void {
    this.query.set('');
    this.search.set('');
  }

  protected load(): void {
    const request = ++this.requestId;
    // Keep the current list (and the search box) on screen while a new search loads.
    const firstLoad = this.decks().length === 0 && !this.search();
    (firstLoad ? this.loading : this.searching).set(true);
    this.error.set('');
    this.api.getDecks(this.tag() ?? '', 1, this.search()).subscribe({
      next: (page) => {
        if (request !== this.requestId) return; // a newer search has started
        this.decks.set(page.results);
        this.total.set(page.count);
        this.nextPage.set(page.next ? 2 : null);
        this.loading.set(false);
        this.searching.set(false);
      },
      error: (err) => {
        if (request !== this.requestId) return;
        this.error.set(httpErrorMessage(err, $localize`Could not load your decks.`));
        this.loading.set(false);
        this.searching.set(false);
      },
    });
  }

  /** Append the next page of decks to the list. */
  protected loadMore(): void {
    const page = this.nextPage();
    if (page === null || this.loadingMore()) return;
    this.loadingMore.set(true);
    this.loadMoreError.set('');
    const request = this.requestId;
    this.api.getDecks(this.tag() ?? '', page, this.search()).subscribe({
      next: (result) => {
        if (request !== this.requestId) return;
        // Skip decks already shown, in case new ones shifted the pages.
        const seen = new Set(this.decks().map((d) => d.id));
        this.decks.update((decks) => [...decks, ...result.results.filter((d) => !seen.has(d.id))]);
        this.total.set(result.count);
        this.nextPage.set(result.next ? page + 1 : null);
        this.loadingMore.set(false);
      },
      error: (err) => {
        this.loadMoreError.set(httpErrorMessage(err, $localize`Could not load more decks.`));
        this.loadingMore.set(false);
      },
    });
  }

  /** A stable accent per deck, so a deck keeps its colour across visits and sorts. */
  protected accent(deck: Deck): string {
    return ACCENTS[deck.id % ACCENTS.length];
  }
}
