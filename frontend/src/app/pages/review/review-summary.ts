import { Component, computed, input, output } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Icon } from '../../shared/icon';

/** End of a review session: what was done, with a small celebration. */
@Component({
  selector: 'app-review-summary',
  imports: [RouterLink, Icon],
  templateUrl: './review-summary.html',
  styleUrl: './review-summary.css',
})
export class ReviewSummary {
  readonly deckId = input.required<string>();
  readonly knew = input.required<number>();
  readonly missed = input.required<number>();
  /** Current study streak; null while unknown. */
  readonly streak = input<number | null>(null);
  /** The last answer can still be taken back. */
  readonly canUndo = input(false);
  /** "Check for more" was pressed. */
  readonly again = output<void>();
  /** "Undo last answer" was pressed. */
  readonly undo = output<void>();

  protected readonly reviewed = computed(() => this.knew() + this.missed());
  protected readonly percentCorrect = computed(() => {
    const total = this.reviewed();
    return total ? Math.round((this.knew() / total) * 100) : 0;
  });
  /** Paper strips for the celebration. */
  protected readonly confetti = Array.from({ length: 18 }, (_, i) => ({
    x: (i * 37) % 100,
    delay: (i * 53) % 420,
    turn: ((i * 71) % 120) - 60,
    tone: ['marker', 'ink', 'miss', 'due'][i % 4],
  }));
}
