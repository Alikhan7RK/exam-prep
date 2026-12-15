import { Component, input } from '@angular/core';

/** True when a key press should be left alone (typing in a field, or a shortcut with modifiers). */
export function shouldIgnoreKey(event: KeyboardEvent): boolean {
  if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return true;
  const target = event.target as HTMLElement | null;
  if (!target) return false;
  return (
    target.isContentEditable ||
    ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)
  );
}

export interface Shortcut {
  keys: string[];
  label: string;
}

/** A small line of keyboard shortcuts, e.g. "Space flip · ← → previous/next". */
@Component({
  selector: 'app-shortcut-hint',
  template: `
    <span class="title">Shortcuts:</span>
    @for (shortcut of shortcuts(); track shortcut.label) {
      <span class="item">
        @for (key of shortcut.keys; track key) {
          <kbd>{{ key }}</kbd>
        }
        {{ shortcut.label }}
      </span>
    }
  `,
  styles: `
    :host {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 0.4rem 1rem;
      margin-top: 1rem;
      color: var(--muted);
      font-size: 0.85rem;
    }
    .title {
      font-weight: 600;
    }
    kbd {
      display: inline-block;
      min-width: 1.5em;
      margin-right: 0.15rem;
      padding: 0 0.35rem;
      font: inherit;
      font-size: 0.8rem;
      text-align: center;
      background: var(--surface, #fff);
      border: 1px solid var(--border);
      border-bottom-width: 2px;
      border-radius: 4px;
    }
  `,
  host: { 'aria-label': 'Keyboard shortcuts' },
})
export class ShortcutHint {
  readonly shortcuts = input.required<Shortcut[]>();
}
