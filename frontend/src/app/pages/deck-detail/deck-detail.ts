import { Component, OnInit, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Card, Deck } from '../../core/models';

@Component({
  selector: 'app-deck-detail',
  imports: [RouterLink],
  templateUrl: './deck-detail.html',
  styleUrl: './deck-detail.css',
})
export class DeckDetail implements OnInit {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  /** Bound from the `:id` route parameter. */
  readonly id = input.required<string>();

  protected readonly deck = signal<Deck | null>(null);
  protected readonly cards = signal<Card[]>([]);
  protected readonly error = signal('');
  protected readonly warning = signal<string>(history.state?.warning ?? '');

  ngOnInit(): void {
    const deckId = Number(this.id());
    forkJoin({ deck: this.api.getDeck(deckId), cards: this.api.getDeckCards(deckId) }).subscribe({
      next: ({ deck, cards }) => {
        this.deck.set(deck);
        this.cards.set(cards);
      },
      error: () => this.error.set('Deck not found.'),
    });
  }

  protected deleteCard(card: Card): void {
    this.api.deleteCard(card.id).subscribe(() => {
      this.cards.update((cards) => cards.filter((c) => c.id !== card.id));
    });
  }

  protected deleteDeck(deck: Deck): void {
    if (confirm(`Delete "${deck.title}" and all its cards?`)) {
      this.api.deleteDeck(deck.id).subscribe(() => this.router.navigate(['/']));
    }
  }
}
