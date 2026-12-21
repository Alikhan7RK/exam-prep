import { Component, input, linkedSignal } from '@angular/core';

import { Icon } from './icon';

/** A card's optional hint, hidden until the user asks for it. */
@Component({
  selector: 'app-card-hint',
  imports: [Icon],
  template: `
    @if (hint()) {
      @if (shown()) {
        <p class="card-hint" role="note"><span class="label" i18n>Hint:</span> {{ hint() }}</p>
      } @else {
        <button type="button" class="link" (click)="shown.set(true)">
          <app-icon name="bulb" [size]="18" />
          <ng-container i18n>Show hint</ng-container>
        </button>
      }
    }
  `,
  styles: `
    :host {
      display: block;
      text-align: center;
      margin: var(--space-2) 0;
      min-height: 2.25rem;
    }
    .card-hint {
      margin: 0;
      padding: var(--space-1) var(--space-3);
      display: inline-block;
      border-radius: var(--radius-sm);
      background: var(--due-soft);
      color: var(--text);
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
