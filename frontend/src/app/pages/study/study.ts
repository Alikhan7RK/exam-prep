import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Card, DeckLanguage } from '../../core/models';
import { SpeakButton, spokenSide } from '../../shared/speak-button';
import { EmptyState } from '../../shared/empty-state';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { CardHint } from '../../shared/card-hint';
import { CardImage } from '../../shared/card-image';
import { Loading } from '../../shared/loading';
import { Flashcard } from '../../shared/flashcard';
import { ClozeText } from '../../shared/cloze-text';
import { Icon } from '../../shared/icon';
import { StarButton } from '../../shared/star-button';
import { Shortcut, ShortcutHint, shouldIgnoreKey } from '../../shared/keyboard';

const SHUFFLE_KEY = 'exam-prep.study-shuffle';
const REVERSE_KEY = 'exam-prep.study-reverse';

@Component({
  selector: 'app-study',
  imports: [
    ClozeText,
    SpeakButton,
    RouterLink,
    Loading,
    ErrorMessage,
    ShortcutHint,
    CardHint,
    EmptyState,
    Flashcard,
    Icon,
    StarButton,
    CardImage,
  ],
  templateUrl: './study.html',
  styleUrl: './study.css',
  host: { '(window:keydown)': 'onKey($event)' },
})
export class Study implements OnInit {
  private readonly api = inject(ApiService);

  /** Bound from the `:id` route parameter. */
  readonly id = input.required<string>();

  /** Cards in deck order, and the order currently shown. */
  private readonly deckCards = signal<Card[]>([]);
  protected readonly cards = signal<Card[]>([]);
  protected readonly shuffled = signal(localStorage.getItem(SHUFFLE_KEY) === '1');
  /** Reverse: the answer is shown first and the question is guessed. */
  protected readonly reversed = signal(localStorage.getItem(REVERSE_KEY) === '1');
  protected readonly index = signal(0);
  protected readonly flipped = signal(false);
  protected readonly loading = signal(true);
  protected readonly error = signal('');
  protected readonly text = { question: $localize`Question`, answer: $localize`Answer` };
  protected readonly shortcuts: Shortcut[] = [
    { keys: [$localize`Space`], label: $localize`flip` },
    { keys: ['←', '→'], label: $localize`previous / next` },
    { keys: ['S'], label: $localize`shuffle on/off` },
    { keys: ['R'], label: $localize`reverse on/off` },
    { keys: ['?'], label: $localize`all shortcuts` },
  ];
  /** The deck's language, for reading cards aloud. */
  protected readonly language = signal<DeckLanguage>('');
  protected readonly spokenSide = spokenSide;
  protected readonly current = computed(() => this.cards()[this.index()]);

  ngOnInit(): void {
    this.load();
    // Best effort: without it cards are read in the browser's default voice.
    this.api.getDeck(Number(this.id())).subscribe({
      next: (deck) => this.language.set(deck.language ?? ''),
      error: () => undefined,
    });
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getDeckCards(Number(this.id())).subscribe({
      next: (cards) => {
        this.deckCards.set(cards);
        this.applyOrder();
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(httpErrorMessage(err, $localize`Could not load the cards.`));
        this.loading.set(false);
      },
    });
  }

  protected flip(): void {
    this.flipped.update((f) => !f);
  }

  /** Clicking the card flips it, unless the click was on a control inside it (the hint). */
  protected onCardClick(event: MouseEvent): void {
    if ((event.target as HTMLElement).closest('button, a')) return;
    this.flip();
  }

  protected next(): void {
    this.go(this.index() + 1);
  }

  protected previous(): void {
    this.go(this.index() - 1);
  }

  /** Turn shuffling on or off; the choice is remembered for next time. */
  protected setShuffled(on: boolean): void {
    this.shuffled.set(on);
    localStorage.setItem(SHUFFLE_KEY, on ? '1' : '0');
    this.applyOrder();
  }

  /** Show answers first (or questions first again); remembered for next time. */
  protected setReversed(on: boolean): void {
    this.reversed.set(on);
    localStorage.setItem(REVERSE_KEY, on ? '1' : '0');
    this.flipped.set(false);
  }

  protected setStarred(card: Card, starred: boolean): void {
    const mark = (cards: Card[]) => cards.map((c) => (c.id === card.id ? { ...c, starred } : c));
    this.deckCards.update(mark);
    this.cards.update(mark);
  }

  /** Deal the cards again in a new random order. */
  protected reshuffle(): void {
    this.applyOrder();
  }

  private applyOrder(): void {
    const cards = [...this.deckCards()];
    if (this.shuffled()) {
      for (let i = cards.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [cards[i], cards[j]] = [cards[j], cards[i]];
      }
    }
    this.cards.set(cards);
    this.index.set(0);
    this.flipped.set(false);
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
      case 's':
      case 'S':
        this.setShuffled(!this.shuffled());
        break;
      case 'r':
      case 'R':
        this.setReversed(!this.reversed());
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
