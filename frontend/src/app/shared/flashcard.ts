import { ChangeDetectionStrategy, Component, input, linkedSignal } from '@angular/core';

/**
 * An index card that flips in 3D between a front (question) and a back (answer).
 *
 * The back is only attached once the card has been flipped, so the answer is not
 * in the page (or read by screen readers) before it is revealed. The hidden face is
 * `inert`. Give every card its own element (e.g. `@for (...; track card.id)`), so a
 * new card starts face up instead of flipping back.
 */
@Component({
  selector: 'app-flashcard',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="inner" [class.flipped]="flipped()">
      <section
        class="face front"
        [attr.aria-hidden]="flipped() ? 'true' : null"
        [attr.inert]="flipped() ? '' : null"
        [attr.aria-label]="frontLabel()"
      >
        <span class="side-label">{{ frontLabel() }}</span>
        <div class="body"><ng-content select="[front]" /></div>
        <div class="foot"><ng-content select="[front-foot]" /></div>
      </section>
      <section
        class="face back"
        [attr.aria-hidden]="flipped() ? null : 'true'"
        [attr.inert]="flipped() ? null : ''"
        [attr.aria-label]="backLabel()"
        aria-live="polite"
      >
        @if (backAttached()) {
          <span class="side-label">{{ backLabel() }}</span>
          <div class="body"><ng-content select="[back]" /></div>
          <div class="foot"><ng-content select="[back-foot]" /></div>
        }
      </section>
    </div>
  `,
  styles: `
    :host {
      display: block;
      height: var(--card-height, clamp(300px, 52vh, 440px));
      perspective: 1600px;
    }
    .inner {
      position: relative;
      height: 100%;
      transform-style: preserve-3d;
      transition: transform var(--dur-slow) var(--ease-in-out);
    }
    .inner.flipped {
      transform: rotateY(180deg);
    }
    .face {
      position: absolute;
      inset: 0;
      display: flex;
      flex-direction: column;
      padding: var(--space-4) var(--space-5) var(--space-4);
      overflow: hidden;
      text-align: center;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      box-shadow: var(--shadow-3);
      backface-visibility: hidden;
      -webkit-backface-visibility: hidden;
    }
    /* Index-card ruling: a header rule and faint lines. */
    .front {
      background:
        linear-gradient(var(--primary-soft), var(--primary-soft)) 0 3.25rem / 100% 2px no-repeat,
        repeating-linear-gradient(
            to bottom,
            transparent 0 calc(2rem - 1px),
            color-mix(in srgb, var(--border) 40%, transparent) calc(2rem - 1px) 2rem
          )
          0 3.3rem / 100% calc(100% - 3.3rem) no-repeat,
        var(--surface);
    }
    .back {
      transform: rotateY(180deg);
      background: var(--surface-2);
    }
    .side-label {
      flex: none;
      height: 2.25rem;
      font-size: var(--text-xs);
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--muted);
    }
    .body {
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: var(--space-3);
      min-height: 0;
      overflow-y: auto;
      overflow-wrap: anywhere;
      white-space: pre-wrap;
    }
    .foot {
      flex: none;
      min-height: 2.75rem;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    @media (max-width: 480px) {
      .face {
        padding-inline: var(--space-4);
      }
    }
    /* No rotation: the faces cross-fade instead. */
    @media (prefers-reduced-motion: reduce) {
      .inner,
      .inner.flipped {
        transform: none;
        transition: none;
      }
      .face {
        transition: opacity 150ms linear !important;
      }
      .back {
        transform: none;
        opacity: 0;
      }
      .inner.flipped .front {
        opacity: 0;
      }
      .inner.flipped .back {
        opacity: 1;
      }
    }
  `,
})
export class Flashcard {
  readonly flipped = input(false);
  readonly frontLabel = input($localize`Question`);
  readonly backLabel = input($localize`Answer`);

  /** Stays true once the card has been flipped, so flipping back still shows the answer. */
  protected readonly backAttached = linkedSignal<boolean, boolean>({
    source: this.flipped,
    computation: (flipped, previous) => flipped || (previous?.value ?? false),
  });
}
