import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Card } from '../../core/models';
import { Study } from './study';

const cards: Card[] = [
  { id: 1, deck: 3, question: 'Capital of France', answer: 'Paris', hint: 'City of light' },
  { id: 2, deck: 3, question: 'Capital of Italy', answer: 'Rome', hint: '' },
];

describe('Study', () => {
  let fixture: ComponentFixture<Study>;
  const api = {
    getDeckCards: vi.fn(() => of(cards)),
    starCard: vi.fn(),
    getDeck: vi.fn(() => of({ id: 1, language: 'ru' })),
  };
  const el = () => fixture.nativeElement as HTMLElement;
  const front = () => el().querySelector('[front].card-question')?.textContent?.trim();
  const backMain = () => el().querySelector('.card-answer')?.textContent?.trim();
  const reverse = () =>
    Array.from(el().querySelectorAll<HTMLLabelElement>('label.toggle'))
      .find((l) => l.textContent?.includes('Reverse'))!
      .querySelector('input')!;

  async function render(): Promise<void> {
    fixture = TestBed.createComponent(Study);
    fixture.componentRef.setInput('id', '3');
    await fixture.whenStable();
  }

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [Study],
      providers: [provideRouter([]), { provide: ApiService, useValue: api }],
    });
  });

  it('shows the question first by default', async () => {
    await render();
    expect(front()).toBe('Capital of France');
    expect(reverse().checked).toBe(false);
    el().querySelector<HTMLButtonElement>('button.flip')!.click();
    await fixture.whenStable();
    expect(backMain()).toBe('Paris');
  });

  it('Reverse shows the answer first and the question on the back, without the hint', async () => {
    await render();
    reverse().click();
    await fixture.whenStable();
    expect(front()).toBe('Paris');
    expect(el().querySelector('.face.front')?.getAttribute('aria-label')).toBe('Answer');
    el().querySelector<HTMLButtonElement>('button.flip')!.click();
    await fixture.whenStable();
    expect(backMain()).toBe('Capital of France');
    expect(el().textContent).not.toContain('Show hint');
    expect(el().textContent).toContain('Show answer');
    expect(localStorage.getItem('exam-prep.study-reverse')).toBe('1');
  });

  it('remembers Reverse and toggles it with R', async () => {
    localStorage.setItem('exam-prep.study-reverse', '1');
    await render();
    expect(front()).toBe('Paris');
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'r' }));
    await fixture.whenStable();
    expect(front()).toBe('Capital of France');
    expect(localStorage.getItem('exam-prep.study-reverse')).toBe('0');
  });
});
