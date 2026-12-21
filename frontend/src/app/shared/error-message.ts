import { Component, input, output } from '@angular/core';

/** An error box with an optional "Try again" button (shown when `retry` is bound). */
@Component({
  selector: 'app-error-message',
  template: `
    <span>{{ message() }}</span>
    @if (retryable()) {
      <button type="button" class="secondary" (click)="retry.emit()" i18n>Try again</button>
    }
  `,
  styles: `
    :host {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      margin: 1rem 0;
      padding: 0.75rem 1rem;
      color: var(--miss);
      background: var(--miss-soft);
      border: 1px solid color-mix(in srgb, var(--miss) 35%, transparent);
      border-radius: 8px;
    }
    button {
      flex-shrink: 0;
    }
  `,
  host: { role: 'alert' },
})
export class ErrorMessage {
  readonly message = input.required<string>();
  readonly retryable = input(true);
  readonly retry = output<void>();
}
