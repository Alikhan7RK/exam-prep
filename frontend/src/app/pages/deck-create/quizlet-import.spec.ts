import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';

import { QuizletImport, countQuizletCards } from './quizlet-import';

describe('countQuizletCards', () => {
  it('counts rows with both a term and a definition', () => {
    expect(countQuizletCards('a\t1\nb\t2\nbroken\n\n', '\t', '\n')).toBe(2);
    expect(countQuizletCards('a\t1\r\nb\t2', '\t', '\n')).toBe(2);
    expect(countQuizletCards('\tonly answer\nonly term\t', '\t', '\n')).toBe(0);
  });

  it('uses the chosen separators', () => {
    expect(countQuizletCards('cat - кошка;dog - собака;', ' - ', ';')).toBe(2);
    expect(countQuizletCards('a,1;b,2', ',', '\n')).toBe(1);
  });

  it('finds nothing with missing or equal separators', () => {
    expect(countQuizletCards('a;b', ';', ';')).toBe(0);
    expect(countQuizletCards('a\tb', '', '\n')).toBe(0);
  });
});

@Component({
  imports: [QuizletImport],
  template: `<app-quizlet-import
    [(text)]="text"
    [(separator)]="separator"
    [(rowSeparator)]="row"
  />`,
})
class Host {
  readonly text = signal('');
  readonly separator = signal('\t');
  readonly row = signal('\n');
}

describe('QuizletImport', () => {
  async function render() {
    const fixture = TestBed.createComponent(Host);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    return { fixture, el, host: fixture.componentInstance };
  }

  function radio(el: HTMLElement, name: string, label: string): HTMLInputElement {
    const labels = Array.from(el.querySelectorAll<HTMLLabelElement>('label.choice'));
    const found = labels.find(
      (l) => l.textContent?.trim() === label && l.querySelector(`input[name=${name}]`),
    );
    return found!.querySelector('input')!;
  }

  it('starts with Tab and New line, and counts the cards found', async () => {
    const { fixture, el, host } = await render();
    expect(radio(el, 'term-separator', 'Tab').checked).toBe(true);
    expect(radio(el, 'row-separator', 'New line').checked).toBe(true);
    const textarea = el.querySelector('textarea')!;
    textarea.value = 'Osmosis\tWater\nCell\tUnit';
    textarea.dispatchEvent(new Event('input'));
    await fixture.whenStable();
    expect(host.text()).toBe('Osmosis\tWater\nCell\tUnit');
    expect(el.querySelector('.found')?.textContent).toContain('2 cards found');
  });

  it('switches to preset and custom separators', async () => {
    const { fixture, el, host } = await render();
    radio(el, 'term-separator', 'Comma').click();
    radio(el, 'row-separator', 'Semicolon').click();
    await fixture.whenStable();
    expect([host.separator(), host.row()]).toEqual([',', ';']);

    radio(el, 'term-separator', 'Custom').click();
    await fixture.whenStable();
    const custom = el.querySelector<HTMLInputElement>('input.custom')!;
    expect(host.separator()).toBe(' - ');
    custom.value = '::';
    custom.dispatchEvent(new Event('input'));
    await fixture.whenStable();
    expect(host.separator()).toBe('::');
  });

  it('says when no cards are found', async () => {
    const { fixture, el, host } = await render();
    host.text.set('no separators here');
    await fixture.whenStable();
    expect(el.querySelector('.found')?.textContent).toContain('No cards found yet');
  });
});
