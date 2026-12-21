import { Component, input } from '@angular/core';

const NON_TEXT_INPUTS = [
  'checkbox',
  'radio',
  'button',
  'submit',
  'reset',
  'range',
  'color',
  'file',
];

/**
 * True when a key press should be left alone: typing in a text field, a key
 * held down, a shortcut with modifiers, or Space on a focused checkbox/radio
 * (which toggles it).
 */
export function shouldIgnoreKey(event: KeyboardEvent): boolean {
  if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return true;
  const target = event.target as HTMLElement | null;
  if (!target) return false;
  if (target.isContentEditable || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT') {
    return true;
  }
  if (target instanceof HTMLInputElement) {
    const isTextField = !NON_TEXT_INPUTS.includes(target.type);
    const isToggle = target.type === 'checkbox' || target.type === 'radio';
    return isTextField || (isToggle && event.key === ' ');
  }
  return false;
}

export interface Shortcut {
  keys: string[];
  label: string;
}

/** A small line of keyboard shortcuts, e.g. "Space flip · ← → previous/next". */
@Component({
  selector: 'app-shortcut-hint',
  template: `
    <span class="title" i18n>Shortcuts:</span>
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
      background: var(--surface);
      border: 1px solid var(--border);
      border-bottom-width: 2px;
      border-radius: 4px;
      opacity: 1; /* the global kbd fades to 0.8, too faint on the muted text */
    }
  `,
  host: { '[attr.aria-label]': 'label' },
})
export class ShortcutHint {
  readonly shortcuts = input.required<Shortcut[]>();
  protected readonly label = $localize`Keyboard shortcuts`;
}
