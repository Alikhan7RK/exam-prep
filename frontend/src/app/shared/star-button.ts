import { Component, inject, input, model, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { Icon } from './icon';

/** A star toggle for one card. The star shows at once and is undone if saving fails. */
@Component({
  selector: 'app-star-button',
  imports: [Icon],
  template: `
    <button
      type="button"
      class="star"
      [class.on]="starred()"
      [attr.aria-pressed]="starred()"
      [attr.aria-label]="starred() ? text.unstar : text.star"
      [title]="starred() ? text.starred : text.starThis"
      [disabled]="saving()"
      (click)="toggle($event)"
    >
      <app-icon name="star" [size]="size()" [filled]="starred()" />
    </button>
  `,
  styles: `
    :host {
      display: inline-flex;
    }
    .star {
      min-width: 40px;
      min-height: 40px;
      padding: 0;
      color: var(--muted);
      background: none;
      border: 1px solid transparent;
    }
    .star:hover:not(:disabled) {
      color: var(--due);
      background: var(--surface-2);
    }
    .star.on {
      color: var(--due);
    }
    .star:disabled {
      opacity: 1;
      cursor: progress;
    }
  `,
})
export class StarButton {
  private readonly api = inject(ApiService);

  readonly cardId = input.required<number>();
  readonly starred = model(false);
  readonly size = input(20);
  protected readonly saving = signal(false);
  protected readonly text = {
    star: $localize`Star card`,
    unstar: $localize`Unstar card`,
    starred: $localize`Starred`,
    starThis: $localize`Star this card`,
  };

  protected toggle(event: Event): void {
    event.stopPropagation(); // e.g. don't flip the card it sits on
    const next = !this.starred();
    this.starred.set(next);
    this.saving.set(true);
    this.api.starCard(this.cardId(), next).subscribe({
      next: (res) => {
        this.starred.set(res.starred);
        this.saving.set(false);
      },
      error: () => {
        this.starred.set(!next);
        this.saving.set(false);
      },
    });
  }
}
