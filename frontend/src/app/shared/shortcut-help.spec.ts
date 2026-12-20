import { ComponentFixture, TestBed } from '@angular/core/testing';

import { ShortcutHelp } from './shortcut-help';

describe('ShortcutHelp', () => {
  let fixture: ComponentFixture<ShortcutHelp>;
  const dialog = () => (fixture.nativeElement as HTMLElement).querySelector('dialog')!;

  beforeEach(async () => {
    // jsdom has no modal dialogs: stand in for showModal and close.
    HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) {
      this.open = true;
    };
    HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) {
      this.open = false;
    };
    fixture = TestBed.createComponent(ShortcutHelp);
    await fixture.whenStable();
  });

  function press(key: string, target: EventTarget = window): void {
    target.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true }));
  }

  it('opens with ? and lists the review and study shortcuts', () => {
    expect(dialog().open).toBe(false);
    press('?');
    expect(dialog().open).toBe(true);
    const text = dialog().textContent ?? '';
    expect(text).toContain('Keyboard shortcuts');
    expect(text).toContain('Undo the last answer');
    expect(text).toContain('Reverse on or off');
  });

  it('closes with the Close button', () => {
    press('?');
    dialog().querySelector('button')!.click();
    expect(dialog().open).toBe(false);
  });

  it('ignores ? typed in a text field', () => {
    const field = document.createElement('input');
    document.body.appendChild(field);
    press('?', field);
    expect(dialog().open).toBe(false);
    field.remove();
  });
});
