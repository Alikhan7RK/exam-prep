import { DatePipe } from '@angular/common';
import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { CardProgress, ReviewCard } from '../../core/models';
import { EmptyState } from '../../shared/empty-state';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { CardHint } from '../../shared/card-hint';
import { Loading } from '../../shared/loading';
import { Shortcut, ShortcutHint, shouldIgnoreKey } from '../../shared/keyboard';

@Component({
  selector: 'app-review',
  imports: [RouterLink, DatePipe, Loading, ErrorMessage, ShortcutHint, CardHint, EmptyState],
  templateUrl: './review.html',
  styleUrl: './review.css',
  host: { '(window:keydown)': 'onKey($event)' },
})
export class Review implements OnInit {
  private readonly api = inject(ApiService);

  /** Bound from the `:id` route parameter. */
  readonly id = input.required<string>();

  protected readonly cards = signal<ReviewCard[]>([]);
  protected readonly index = signal(0);
  protected readonly revealed = signal(false);
  protected readonly loading = signal(true);
  protected readonly sending = signal(false);
  protected readonly error = signal('');
  protected readonly knew = signal(0);
  protected readonly missed = signal(0);
  protected readonly lastResult = signal<CardProgress | null>(null);

  protected readonly shortcuts: Shortcut[] = [
    { keys: ['Space'], label: 'show answer' },
    { keys: ['1'], label: "I didn't" },
    { keys: ['2'], label: 'I knew it' },
  ];
  protected readonly current = computed(() => this.cards()[this.index()]);
  protected readonly done = computed(
    () => !this.loading() && this.index() >= this.cards().length,
  );

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getReview(Number(this.id())).subscribe({
      next: (session) => {
        this.cards.set(session.cards);
        this.index.set(0);
        this.knew.set(0);
        this.missed.set(0);
        this.revealed.set(false);
        this.lastResult.set(null);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(httpErrorMessage(err, 'Could not load the cards due for review.'));
        this.loading.set(false);
      },
    });
  }

  protected reveal(): void {
    this.revealed.set(true);
  }

  protected onKey(event: KeyboardEvent): void {
    if (shouldIgnoreKey(event) || !this.current() || this.done()) return;
    if (event.key === ' ') {
      event.preventDefault();
      this.revealed.update((shown) => !shown);
    } else if (this.revealed() && (event.key === '1' || event.key === '2')) {
      event.preventDefault();
      this.answer(event.key === '2');
    }
  }

  protected answer(correct: boolean): void {
    const card = this.current();
    if (!card || this.sending()) return;
    this.sending.set(true);
    this.error.set('');
    this.api.answerCard(card.id, correct).subscribe({
      next: (progress) => {
        (correct ? this.knew : this.missed).update((n) => n + 1);
        this.lastResult.set(progress);
        this.sending.set(false);
        this.revealed.set(false);
        this.index.update((i) => i + 1);
      },
      error: (err) => {
        this.sending.set(false);
        this.error.set(httpErrorMessage(err, 'Could not save your answer. Try again.'));
      },
    });
  }
}
