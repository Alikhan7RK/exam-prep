import { Component, OnInit, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Card, Deck } from '../../core/models';

@Component({
  selector: 'app-deck-detail',
  imports: [RouterLink, FormsModule],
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

  /** The card being edited, with its draft text. */
  protected readonly editingId = signal<number | null>(null);
  protected draftQuestion = '';
  protected draftAnswer = '';
  protected readonly saving = signal(false);
  protected readonly cardError = signal('');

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

  protected startEdit(card: Card): void {
    this.editingId.set(card.id);
    this.draftQuestion = card.question;
    this.draftAnswer = card.answer;
    this.cardError.set('');
  }

  protected cancelEdit(): void {
    this.editingId.set(null);
    this.cardError.set('');
  }

  protected saveEdit(card: Card): void {
    const question = this.draftQuestion.trim();
    const answer = this.draftAnswer.trim();
    if (!question || !answer) {
      this.cardError.set('Question and answer cannot be empty.');
      return;
    }
    this.saving.set(true);
    this.api.updateCard(card.id, { question, answer }).subscribe({
      next: (updated) => {
        this.cards.update((cards) => cards.map((c) => (c.id === updated.id ? updated : c)));
        this.saving.set(false);
        this.editingId.set(null);
      },
      error: () => {
        this.saving.set(false);
        this.cardError.set('Could not save the card.');
      },
    });
  }

  protected deleteCard(card: Card): void {
    if (!confirm(`Delete the card "${card.question}"?`)) {
      return;
    }
    this.api.deleteCard(card.id).subscribe({
      next: () => this.cards.update((cards) => cards.filter((c) => c.id !== card.id)),
      error: () => this.cardError.set('Could not delete the card.'),
    });
  }

  protected deleteDeck(deck: Deck): void {
    if (confirm(`Delete "${deck.title}" and all its cards?`)) {
      this.api.deleteDeck(deck.id).subscribe(() => this.router.navigate(['/']));
    }
  }
}
