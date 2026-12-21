import { ChangeDetectionStrategy, Component, inject } from '@angular/core';

import { ServerWake } from '../../core/server-wake';

/** "Waking up the server" note shown while the first API call waits on a cold start. */
@Component({
  selector: 'app-wake-notice',
  changeDetection: ChangeDetectionStrategy.OnPush,
  // The live region is always in the page so screen readers announce the note.
  template: `
    @if (wake.waking()) {
      <p class="notice">
        <span class="pulse" aria-hidden="true"></span>
        <span i18n
          ><strong>Waking up the server,</strong> this can take up to a minute on the free
          plan.</span
        >
      </p>
    }
  `,
  styles: `
    :host {
      position: fixed;
      inset: auto var(--space-4) var(--space-5);
      z-index: 50;
      display: flex;
      justify-content: center;
      pointer-events: none;
    }
    .notice {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      max-width: 34rem;
      margin: 0;
      padding: var(--space-3) var(--space-5);
      color: var(--text);
      font-size: var(--text-sm);
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 4px solid var(--marker);
      border-radius: var(--radius);
      box-shadow: var(--shadow-3);
      animation: notice-in var(--dur-slow) var(--ease-out);
    }
    .pulse {
      flex: none;
      width: 0.625rem;
      height: 0.625rem;
      background: var(--primary);
      border-radius: 50%;
      animation: pulse 1.4s var(--ease-in-out) infinite;
    }
    @keyframes notice-in {
      from {
        opacity: 0;
        transform: translateY(12px);
      }
    }
    @keyframes pulse {
      50% {
        opacity: 0.35;
        transform: scale(0.7);
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .notice,
      .pulse {
        animation: none;
      }
    }
  `,
  host: { role: 'status' },
})
export class WakeNotice {
  protected readonly wake = inject(ServerWake);
}
