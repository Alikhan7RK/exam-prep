import { Component, input } from '@angular/core';

/** A friendly placeholder for an empty list, with a short explanation and actions. */
@Component({
  selector: 'app-empty-state',
  template: `
    <div class="icon" aria-hidden="true">{{ icon() }}</div>
    <h2>{{ heading() }}</h2>
    <div class="text"><ng-content /></div>
    <div class="actions"><ng-content select="[actions]" /></div>
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      gap: 0.5rem;
      padding: 2rem 1rem;
      margin: 1rem 0;
      border: 1px dashed var(--border);
      border-radius: 12px;
      background: var(--surface);
    }
    .icon {
      font-size: 2.5rem;
      line-height: 1;
    }
    h2 {
      margin: 0.25rem 0 0;
      font-size: 1.2rem;
    }
    .text {
      color: var(--muted);
      max-width: 32rem;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 0.5rem;
      margin-top: 0.5rem;
    }
    .actions:empty {
      display: none;
    }
  `,
})
export class EmptyState {
  readonly icon = input('📭');
  readonly heading = input.required<string>();
}
