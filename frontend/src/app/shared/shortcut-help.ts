import { Component, ElementRef, viewChild } from '@angular/core';

import { shouldIgnoreKey } from './keyboard';

interface ShortcutGroup {
  title: string;
  shortcuts: { keys: string[]; label: string }[];
}

export const SHORTCUT_GROUPS: ShortcutGroup[] = [
  {
    title: $localize`Review`,
    shortcuts: [
      { keys: [$localize`Space`], label: $localize`Show the answer` },
      { keys: ['1'], label: $localize`I didn't know it` },
      { keys: ['2'], label: $localize`I knew it` },
      { keys: ['U'], label: $localize`Undo the last answer` },
    ],
  },
  {
    title: $localize`Study`,
    shortcuts: [
      { keys: [$localize`Space`], label: $localize`Flip the card` },
      { keys: ['←', '→'], label: $localize`Previous / next card` },
      { keys: ['S'], label: $localize`Shuffle on or off` },
      { keys: ['R'], label: $localize`Reverse on or off` },
    ],
  },
  {
    title: $localize`Anywhere`,
    shortcuts: [
      { keys: ['?'], label: $localize`Show these shortcuts` },
      { keys: ['Esc'], label: $localize`Close this dialog` },
    ],
  },
];

/** The keyboard shortcuts, in a dialog that "?" opens from any page. */
@Component({
  selector: 'app-shortcut-help',
  host: { '(window:keydown)': 'onKey($event)' },
  template: `
    <dialog #dialog class="help" aria-labelledby="shortcut-help-title">
      <div class="head">
        <h2 id="shortcut-help-title" i18n>Keyboard shortcuts</h2>
        <button type="button" class="secondary small" (click)="close()" i18n>Close</button>
      </div>
      @for (group of groups; track group.title) {
        <section>
          <h3>{{ group.title }}</h3>
          <dl>
            @for (shortcut of group.shortcuts; track shortcut.label) {
              <div>
                <dt>
                  @for (key of shortcut.keys; track key) {
                    <kbd>{{ key }}</kbd>
                  }
                </dt>
                <dd>{{ shortcut.label }}</dd>
              </div>
            }
          </dl>
        </section>
      }
    </dialog>
  `,
  styles: `
    .help {
      width: min(30rem, calc(100vw - 2rem));
      max-height: calc(100dvh - 2rem);
      padding: var(--space-5);
      color: var(--text);
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-2);
    }
    .help::backdrop {
      background: rgb(0 0 0 / 40%);
    }
    .head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-3);
      margin-bottom: var(--space-3);
    }
    h2 {
      margin: 0;
      font-size: var(--text-xl);
    }
    h3 {
      margin: var(--space-4) 0 var(--space-2);
      font-size: var(--text-sm);
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }
    dl {
      display: grid;
      gap: var(--space-2);
      margin: 0;
    }
    dl > div {
      display: grid;
      grid-template-columns: 7rem 1fr;
      align-items: center;
      gap: var(--space-3);
    }
    dt {
      display: flex;
      gap: var(--space-1);
    }
    dd {
      margin: 0;
    }
  `,
})
export class ShortcutHelp {
  private readonly dialog = viewChild.required<ElementRef<HTMLDialogElement>>('dialog');
  protected readonly groups = SHORTCUT_GROUPS;

  open(): void {
    const dialog = this.dialog().nativeElement;
    if (!dialog.open) dialog.showModal();
  }

  close(): void {
    this.dialog().nativeElement.close();
  }

  protected onKey(event: KeyboardEvent): void {
    if (event.key !== '?' || shouldIgnoreKey(event)) return;
    event.preventDefault();
    this.open();
  }
}
