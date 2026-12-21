import { ChangeDetectionStrategy, Component, effect, input, signal } from '@angular/core';

/**
 * A card's picture. Nothing is shown when the card has none, or when the address does not
 * load (a broken link should not leave a broken-image icon on the card).
 */
@Component({
  selector: 'app-card-image',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (url() && !failed()) {
      <img
        [src]="url()"
        alt="Picture for this card"
        i18n-alt
        loading="lazy"
        referrerpolicy="no-referrer"
        (error)="failed.set(true)"
      />
    }
  `,
  styles: `
    :host {
      display: block;
      max-width: 100%;
    }
    :host:empty {
      display: none;
    }
    img {
      display: block;
      max-width: 100%;
      max-height: var(--card-image-height, 11rem);
      margin: 0 auto;
      object-fit: contain;
      border-radius: var(--radius);
    }
  `,
})
export class CardImage {
  readonly url = input<string | undefined>('');
  protected readonly failed = signal(false);

  constructor() {
    // A new address gets a new chance to load.
    effect(() => {
      this.url();
      this.failed.set(false);
    });
  }
}
