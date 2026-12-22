import { DatePipe } from '@angular/common';
import {
  Component,
  OnDestroy,
  OnInit,
  booleanAttribute,
  computed,
  inject,
  input,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { CardProgress, DeckLanguage, ReviewAlgorithm, ReviewCard } from '../../core/models';
import { SpeakButton, spokenSide } from '../../shared/speak-button';
import { EmptyState } from '../../shared/empty-state';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { CardHint } from '../../shared/card-hint';
import { CardImage } from '../../shared/card-image';
import { Flashcard } from '../../shared/flashcard';
import { ClozeText } from '../../shared/cloze-text';
import { Icon } from '../../shared/icon';
import { Loading } from '../../shared/loading';
import { Shortcut, ShortcutHint, shouldIgnoreKey } from '../../shared/keyboard';
import { ReviewSummary } from './review-summary';
import { reviewSize, takeSession } from '../../core/review-size';
import { StarButton } from '../../shared/star-button';

/** Time is reported in pieces of at most 4 hours (the API's limit). */
const MAX_REPORT_SECONDS = 4 * 60 * 60;

/** 75 → "1:15", 3725 → "1:02:05". */
export function formatClock(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = String(seconds % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${s}` : `${m}:${s}`;
}

/** The SM-2 answer buttons: their grade (0–5), key and label. */
export const SM2_GRADES = [
  { grade: 1, key: '1', label: $localize`Again`, style: 'miss' },
  { grade: 3, key: '2', label: $localize`Hard`, style: 'hard' },
  { grade: 4, key: '3', label: $localize`Good`, style: 'hit' },
  { grade: 5, key: '4', label: $localize`Easy`, style: 'easy' },
] as const;

@Component({
  selector: 'app-review',
  imports: [
    ClozeText,
    SpeakButton,
    RouterLink,
    DatePipe,
    Loading,
    ErrorMessage,
    ShortcutHint,
    CardHint,
    EmptyState,
    Flashcard,
    Icon,
    ReviewSummary,
    StarButton,
    CardImage,
  ],
  templateUrl: './review.html',
  styleUrl: './review.css',
  host: { '(window:keydown)': 'onKey($event)' },
})
export class Review implements OnInit, OnDestroy {
  private readonly api = inject(ApiService);

  /** Bound from the `:id` route parameter. */
  readonly id = input.required<string>();
  /** `?starred=1`: review only the due cards the user starred. */
  readonly starred = input(false, { transform: booleanAttribute });
  /** `?hardest=1`: practise the deck's 10 most-missed cards, due or not. */
  readonly hardest = input(false, { transform: booleanAttribute });

  protected readonly cards = signal<ReviewCard[]>([]);
  protected readonly index = signal(0);
  protected readonly revealed = signal(false);
  protected readonly loading = signal(true);
  protected readonly sending = signal(false);
  protected readonly error = signal('');
  protected readonly knew = signal(0);
  protected readonly missed = signal(0);
  /** Where the card just answered went; shown briefly as a toast. */
  protected readonly toast = signal<{
    progress: CardProgress;
    correct: boolean;
    key: number;
  } | null>(null);
  private toastTimer?: ReturnType<typeof setTimeout>;
  /** The card just answered, animating out over the next one. */
  protected readonly leaving = signal<{ card: ReviewCard; correct: boolean } | null>(null);
  private leavingTimer?: ReturnType<typeof setTimeout>;
  /** The last answer given in this session, which can be undone. */
  protected readonly lastAnswer = signal<{ card: ReviewCard; correct: boolean } | null>(null);

  /** The deck's language, for reading cards aloud. */
  protected readonly language = signal<DeckLanguage>('');
  protected readonly spokenSide = spokenSide;
  /** The user's review method; SM-2 asks for a grade instead of right/wrong. */
  protected readonly algorithm = signal<ReviewAlgorithm>('leitner');
  protected readonly grades = SM2_GRADES;
  protected readonly shortcuts = computed<Shortcut[]>(() => [
    { keys: [$localize`Space`], label: $localize`show answer` },
    ...(this.algorithm() === 'sm2'
      ? SM2_GRADES.map((g) => ({ keys: [g.key], label: g.label }))
      : [
          { keys: ['1'], label: $localize`I didn't` },
          { keys: ['2'], label: $localize`I knew it` },
        ]),
    { keys: ['U'], label: $localize`undo` },
    { keys: ['?'], label: $localize`all shortcuts` },
  ]);
  /** Current study streak, fetched when the session ends. */
  protected readonly streak = signal<number | null>(null);
  protected readonly current = computed(() => this.cards()[this.index()]);
  protected readonly done = computed(() => !this.loading() && this.index() >= this.cards().length);

  /** Seconds spent in this session (only while the tab is visible), and those not yet
   * reported to the server. */
  protected readonly elapsed = signal(0);
  private unreported = 0;
  private timer: ReturnType<typeof setInterval> | undefined;
  protected readonly clock = computed(() => formatClock(this.elapsed()));

  ngOnInit(): void {
    this.timer = setInterval(() => this.tick(), 1000);
    this.load();
    this.loadLanguage();
    // Leitner (right/wrong) until the settings say otherwise, also if they fail to load.
    this.api.getSettings().subscribe({
      next: (settings) => this.algorithm.set(settings.algorithm ?? 'leitner'),
      error: () => undefined,
    });
  }

  /** Best effort: without it cards are read in the browser's default voice. */
  private loadLanguage(): void {
    this.api.getDeck(Number(this.id())).subscribe({
      next: (deck) => this.language.set(deck.language ?? ''),
      error: () => undefined,
    });
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getReview(Number(this.id()), this.starred(), this.hardest()).subscribe({
      next: (session) => {
        this.cards.set(this.hardest() ? session.cards : takeSession(session.cards, reviewSize()));
        this.index.set(0);
        this.knew.set(0);
        this.missed.set(0);
        this.revealed.set(false);
        this.toast.set(null);
        this.lastAnswer.set(null);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(httpErrorMessage(err, $localize`Could not load the cards due for review.`));
        this.loading.set(false);
      },
    });
  }

  private tick(): void {
    if (this.loading() || this.done() || !this.current() || document.hidden) return;
    this.elapsed.update((s) => s + 1);
    this.unreported++;
  }

  /** Send the time not yet reported; called when the session ends and when leaving. */
  private reportTime(): void {
    const seconds = Math.min(this.unreported, MAX_REPORT_SECONDS);
    if (seconds < 1) return;
    this.unreported = 0;
    this.api.reportStudyTime(seconds).subscribe({ error: () => undefined });
  }

  ngOnDestroy(): void {
    clearInterval(this.timer);
    this.reportTime();
  }

  protected setStarred(card: ReviewCard, starred: boolean): void {
    this.cards.update((cards) => cards.map((c) => (c.id === card.id ? { ...c, starred } : c)));
  }

  protected reveal(): void {
    this.revealed.set(true);
  }

  protected onKey(event: KeyboardEvent): void {
    if (shouldIgnoreKey(event)) return;
    if ((event.key === 'u' || event.key === 'U') && this.lastAnswer()) {
      event.preventDefault();
      this.undo();
      return;
    }
    if (!this.current() || this.done()) return;
    if (event.key === ' ') {
      event.preventDefault();
      this.revealed.update((shown) => !shown);
    } else if (this.revealed() && this.algorithm() === 'sm2') {
      const grade = SM2_GRADES.find((g) => g.key === event.key);
      if (grade) {
        event.preventDefault();
        this.grade(grade.grade);
      }
    } else if (this.revealed() && (event.key === '1' || event.key === '2')) {
      event.preventDefault();
      this.answer(event.key === '2');
    }
  }

  /** An SM-2 answer: 3 or more counts as remembered. */
  protected grade(grade: number): void {
    this.answer(grade >= 3, grade);
  }

  protected answer(correct: boolean, grade?: number): void {
    const card = this.current();
    if (!card || this.sending()) return;
    this.sending.set(true);
    this.error.set('');
    const request =
      grade === undefined
        ? this.api.answerCard(card.id, correct)
        : this.api.answerCard(card.id, correct, grade);
    request.subscribe({
      next: (progress) => {
        (correct ? this.knew : this.missed).update((n) => n + 1);
        this.lastAnswer.set({ card, correct });
        this.animateOut(card, correct);
        this.showToast(progress, correct);
        this.sending.set(false);
        this.revealed.set(false);
        this.index.update((i) => i + 1);
        if (this.done()) {
          this.reportTime();
          this.loadStreak();
        }
      },
      error: (err) => {
        this.sending.set(false);
        this.error.set(httpErrorMessage(err, $localize`Could not save your answer. Try again.`));
      },
    });
  }

  /** Take back the last answer: its card comes back, in the box it was in before. */
  protected undo(): void {
    const last = this.lastAnswer();
    if (!last || this.sending()) return;
    this.sending.set(true);
    this.error.set('');
    this.api.undoAnswer(last.card.id).subscribe({
      next: (progress) => {
        (last.correct ? this.knew : this.missed).update((n) => Math.max(n - 1, 0));
        this.cards.update((cards) =>
          cards.map((c) =>
            c.id === last.card.id
              ? { ...c, box: progress.box, next_review: progress.next_review }
              : c,
          ),
        );
        this.index.update((i) => Math.max(i - 1, 0));
        this.revealed.set(false);
        this.toast.set(null);
        this.leaving.set(null);
        this.lastAnswer.set(null);
        this.sending.set(false);
      },
      error: (err) => {
        this.sending.set(false);
        this.error.set(httpErrorMessage(err, $localize`Could not undo the answer.`));
      },
    });
  }

  private loadStreak(): void {
    this.streak.set(null);
    this.api.getStats().subscribe({
      next: (stats) => this.streak.set(stats.current_streak),
      error: () => this.streak.set(null),
    });
  }

  private showToast(progress: CardProgress, correct: boolean): void {
    clearTimeout(this.toastTimer);
    this.toast.set({ progress, correct, key: Date.now() });
    // The fade-out animation clears it; this is the fallback.
    this.toastTimer = setTimeout(() => this.toast.set(null), 4000);
  }

  /** Leave the answered card on screen for its exit animation (skipped with reduced motion). */
  private animateOut(card: ReviewCard, correct: boolean): void {
    clearTimeout(this.leavingTimer);
    if (prefersReducedMotion()) {
      this.leaving.set(null);
      return;
    }
    this.leaving.set({ card, correct });
    // In case animationend never fires (e.g. a background tab).
    this.leavingTimer = setTimeout(() => this.leaving.set(null), 900);
  }

  protected onLeft(event: AnimationEvent): void {
    if (event.target === event.currentTarget && !event.pseudoElement) {
      this.leaving.set(null);
    }
  }
}

function prefersReducedMotion(): boolean {
  return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
}
