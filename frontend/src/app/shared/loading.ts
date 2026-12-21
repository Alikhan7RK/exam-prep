import { Component, input } from '@angular/core';

@Component({
  selector: 'app-loading',
  template: `<span class="spinner" aria-hidden="true"></span>{{ label() }}`,
  styles: `
    :host {
      display: flex;
      align-items: center;
      gap: 0.6rem;
      padding: 1.5rem 0;
      color: var(--muted);
    }
    .spinner {
      width: 1.1rem;
      height: 1.1rem;
      border: 2px solid var(--border);
      border-top-color: var(--primary);
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .spinner {
        animation-duration: 2.5s;
      }
    }
  `,
  host: { role: 'status' },
})
export class Loading {
  readonly label = input($localize`Loading…`);
}
