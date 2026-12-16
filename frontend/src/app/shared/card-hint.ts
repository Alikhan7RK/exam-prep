import { Component, input, linkedSignal } from '@angular/core';

/** A card's optional hint, hidden until the user asks for it. */
@Component({
  selector: 'app-card-hint',
  template: `
    @if (hint()) {
      @if (shown()) {
        <p class="card-hint" role="note"><span class="label">Hint:</span> {{ hint() }}</p>
      } @else {
        <button type="button" class="link" (click)="shown.set(true)">💡 Show hint</button>
      }
    }
  `,
  styles: `
    :host {
      display: block;
      text-align: center;
      margin: 0.75rem 0;
      min-height: 1.75rem;
    }
    .card-hint {
      margin: 0;
      padding: 0.4rem 0.75rem;
      display: inline-block;
      border-radius: 6px;
      background: var(--primary-soft);
    }
    .label {
      font-weight: 600;
    }
  `,
})
export class CardHint {
  readonly hint = input<string | undefined>('');
  /** Changes with every card, so the hint is hidden again on the next one. */
  readonly cardId = input<number>();

  protected readonly shown = linkedSignal({
    source: () => [this.cardId(), this.hint()],
    computation: () => false,
  });
}
