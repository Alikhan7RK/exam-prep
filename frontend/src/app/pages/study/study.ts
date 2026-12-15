import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Card } from '../../core/models';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { Loading } from '../../shared/loading';
import { Shortcut, ShortcutHint, shouldIgnoreKey } from '../../shared/keyboard';

@Component({
  selector: 'app-study',
  imports: [RouterLink, Loading, ErrorMessage, ShortcutHint],
  templateUrl: './study.html',
  styleUrl: './study.css',
  host: { '(window:keydown)': 'onKey($event)' },
})
export class Study implements OnInit {
  private readonly api = inject(ApiService);

  /** Bound from the `:id` route parameter. */
  readonly id = input.required<string>();

  protected readonly cards = signal<Card[]>([]);
  protected readonly index = signal(0);
  protected readonly flipped = signal(false);
  protected readonly loading = signal(true);
  protected readonly error = signal('');
  protected readonly shortcuts: Shortcut[] = [
    { keys: ['Space'], label: 'flip' },
    { keys: ['←', '→'], label: 'previous / next' },
  ];
  protected readonly current = computed(() => this.cards()[this.index()]);

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getDeckCards(Number(this.id())).subscribe({
      next: (cards) => {
        this.cards.set(cards);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(httpErrorMessage(err, 'Could not load the cards.'));
        this.loading.set(false);
      },
    });
  }

  protected flip(): void {
    this.flipped.update((f) => !f);
  }

  protected next(): void {
    this.go(this.index() + 1);
  }

  protected previous(): void {
    this.go(this.index() - 1);
  }

  protected shuffle(): void {
    const cards = [...this.cards()];
    for (let i = cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [cards[i], cards[j]] = [cards[j], cards[i]];
    }
    this.cards.set(cards);
    this.go(0);
  }

  protected onKey(event: KeyboardEvent): void {
    if (shouldIgnoreKey(event) || !this.current()) return;
    switch (event.key) {
      case 'ArrowRight':
        event.preventDefault();
        this.next();
        break;
      case 'ArrowLeft':
        event.preventDefault();
        this.previous();
        break;
      case ' ':
        // Also stops a focused button from being "clicked" by the space bar.
        event.preventDefault();
        this.flip();
        break;
    }
  }

  private go(index: number): void {
    if (index < 0 || index >= this.cards().length) return;
    this.index.set(index);
    this.flipped.set(false);
  }
}
