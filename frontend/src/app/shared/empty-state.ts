import { Component, input } from '@angular/core';

import { Icon, IconName } from './icon';

/** A friendly placeholder for an empty list, with a short explanation and actions. */
@Component({
  selector: 'app-empty-state',
  imports: [Icon],
  template: `
    <div class="icon"><app-icon [name]="icon()" [size]="30" /></div>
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
      gap: var(--space-2);
      padding: var(--space-7) var(--space-4);
      margin: var(--space-4) 0;
      border: 1.5px dashed var(--border);
      border-radius: var(--radius-lg);
      background: var(--surface);
    }
    .icon {
      display: grid;
      place-items: center;
      width: 64px;
      height: 64px;
      margin-bottom: var(--space-2);
      color: var(--primary);
      background: var(--primary-soft);
      border-radius: 50%;
      box-shadow: inset 0 -10px 0 color-mix(in srgb, var(--marker) 55%, transparent);
    }
    h2 {
      margin: 0;
      font-size: var(--text-xl);
    }
    .text {
      color: var(--muted);
      max-width: 32rem;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: var(--space-3);
      margin-top: var(--space-3);
    }
    .actions:empty {
      display: none;
    }
  `,
})
export class EmptyState {
  readonly icon = input<IconName>('inbox');
  readonly heading = input.required<string>();
}
