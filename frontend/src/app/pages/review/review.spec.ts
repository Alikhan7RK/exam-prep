import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Observable, of, throwError } from 'rxjs';
import { HttpErrorResponse } from '@angular/common/http';

import { ApiService } from '../../core/api.service';
import { CardProgress, ReviewCard, ReviewSession, Stats } from '../../core/models';
import { Review, formatClock } from './review';

const card = (id: number, question: string, answer: string): ReviewCard => ({
  id,
  deck: 1,
  question,
  answer,
  hint: '',
  box: null,
  next_review: null,
});

describe('Review', () => {
  let fixture: ComponentFixture<Review>;
  let api: {
    getReview: ReturnType<
      typeof vi.fn<(id: number, starred?: boolean, hardest?: boolean) => Observable<ReviewSession>>
    >;
    answerCard: ReturnType<
      typeof vi.fn<(id: number, correct: boolean) => Observable<CardProgress>>
    >;
    getStats: ReturnType<typeof vi.fn<() => Observable<Stats>>>;
    undoAnswer: ReturnType<typeof vi.fn>;
    getSettings: ReturnType<typeof vi.fn>;
    getDeck: ReturnType<typeof vi.fn>;
    reportStudyTime: ReturnType<typeof vi.fn>;
  };

  const text = () => (fixture.nativeElement as HTMLElement).textContent ?? '';
  const button = (label: RegExp) =>
    Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('button')).find((b) =>
      label.test(b.textContent ?? ''),
    );

  async function render(cards: ReviewCard[], starred?: string): Promise<void> {
    api.getReview.mockReturnValue(of({ deck: 1, due_count: cards.length, cards }));
    fixture = TestBed.createComponent(Review);
    fixture.componentRef.setInput('id', '1');
    if (starred !== undefined) {
      fixture.componentRef.setInput('starred', starred);
    }
    await fixture.whenStable();
  }

  async function press(key: string): Promise<void> {
    window.dispatchEvent(new KeyboardEvent('keydown', { key }));
    await fixture.whenStable();
  }

  beforeEach(() => {
    api = {
      getReview: vi.fn(),
      answerCard: vi.fn((id: number, correct: boolean) =>
        of({ card: id, box: correct ? 2 : 1, next_review: '2026-12-20' }),
      ),
      getStats: vi.fn(() => of({ current_streak: 4 } as Stats)),
      undoAnswer: vi.fn((id: number) => of({ card: id, box: null, next_review: null })),
      getSettings: vi.fn(() => of({ algorithm: 'leitner' })),
      getDeck: vi.fn(() => of({ id: 1, language: 'kk' })),
      reportStudyTime: vi.fn((seconds: number) => of({ date: '', seconds, minutes: 0 })),
    };
    TestBed.configureTestingModule({
      imports: [Review],
      providers: [provideRouter([]), { provide: ApiService, useValue: api }],
    });
  });

  it('asks for a grade with Again / Hard / Good / Easy in SM-2 mode', async () => {
    api.getSettings.mockReturnValue(of({ algorithm: 'sm2' }));
    await render([card(1, 'France', 'Paris'), card(2, 'Spain', 'Madrid'), card(3, 'Peru', 'Lima')]);
    await press(' ');
    expect(button(/I knew it/)).toBeUndefined();
    const grades = Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll('.grades button'),
    ).map((b) => b.textContent?.replace(/\s+/g, ' ').trim());
    expect(grades).toEqual(['Again 1', 'Hard 2', 'Good 3', 'Easy 4']);

    button(/Hard/)?.click();
    await fixture.whenStable();
    expect(api.answerCard).toHaveBeenLastCalledWith(1, true, 3);

    await press(' ');
    await press('4');
    expect(api.answerCard).toHaveBeenLastCalledWith(2, true, 5);
    await press(' ');
    await press('1');
    expect(api.answerCard).toHaveBeenLastCalledWith(3, false, 1);
    expect(text()).toContain('Next review');
    expect(text()).not.toContain('Moved to box');
  });

  it('times the session and reports the time when it ends', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    try {
      await render([card(1, 'France', 'Paris')]);
      expect(text()).toContain('0:00');
      vi.advanceTimersByTime(75_000);
      fixture.detectChanges();
      expect(text()).toContain('1:15');
      await press(' ');
      await press('2');
      expect(api.reportStudyTime).toHaveBeenCalledExactlyOnceWith(75);
      // The summary doesn't count, and leaving reports nothing more.
      vi.advanceTimersByTime(10_000);
      fixture.destroy();
      expect(api.reportStudyTime).toHaveBeenCalledTimes(1);
    } finally {
      vi.useRealTimers();
    }
  });

  it('reports the time spent when the page is left mid-session', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    try {
      await render([card(1, 'France', 'Paris'), card(2, 'Spain', 'Madrid')]);
      vi.advanceTimersByTime(30_000);
      fixture.destroy();
      expect(api.reportStudyTime).toHaveBeenCalledExactlyOnceWith(30);
    } finally {
      vi.useRealTimers();
    }
  });

  it('formats the clock', () => {
    expect(formatClock(0)).toBe('0:00');
    expect(formatClock(75)).toBe('1:15');
    expect(formatClock(3725)).toBe('1:02:05');
  });

  it('loads the due cards of the deck from the route id', async () => {
    await render([card(1, 'France', 'Paris')]);
    expect(api.getReview).toHaveBeenCalledWith(1, false, false);
    expect(text()).toContain('Card 1 of 1');
    expect(text()).toContain('New card');
    expect(text()).toContain('France');
    expect(text()).not.toContain('Paris');
  });

  it('reviews only starred cards with ?starred=1', async () => {
    await render([{ ...card(1, 'France', 'Paris'), starred: true }], '1');
    expect(api.getReview).toHaveBeenCalledWith(1, true, false);
    expect(text()).toContain('Review starred');
    expect(
      (fixture.nativeElement as HTMLElement)
        .querySelector('button[aria-label="Unstar card"]')
        ?.getAttribute('aria-pressed'),
    ).toBe('true');
  });

  it('practises the hardest cards with ?hardest=1, all of them in the order given', async () => {
    localStorage.setItem('exam-prep.review-size', '10');
    const cards = Array.from({ length: 12 }, (_, i) => card(i + 1, `Q${i + 1}`, `A${i + 1}`));
    api.getReview.mockReturnValue(of({ deck: 1, due_count: cards.length, cards }));
    fixture = TestBed.createComponent(Review);
    fixture.componentRef.setInput('id', '1');
    fixture.componentRef.setInput('hardest', '1');
    await fixture.whenStable();
    expect(api.getReview).toHaveBeenCalledWith(1, false, true);
    expect(text()).toContain('Practice hardest cards');
    expect(text()).toContain('Card 1 of 12');
    expect(text()).toContain('Q1');
    localStorage.removeItem('exam-prep.review-size');
  });

  it('says no starred cards are due when the starred review is empty', async () => {
    await render([], '1');
    expect(text()).toContain('No starred cards are due today.');
  });

  it('takes only as many cards as the saved session size', async () => {
    localStorage.setItem('exam-prep.review-size', '10');
    const many = Array.from({ length: 12 }, (_, i) => card(i + 1, `Q${i + 1}`, `A${i + 1}`));
    await render(many);
    expect(text()).toContain('Card 1 of 10');
    localStorage.removeItem('exam-prep.review-size');
  });

  describe('undo', () => {
    it('brings back the last card and takes its answer out of the count', async () => {
      await render([card(1, 'France', 'Paris'), card(2, 'Italy', 'Rome')]);
      expect(button(/Undo last answer/)).toBeUndefined();
      button(/Show answer/)!.click();
      await fixture.whenStable();
      button(/I knew it/)!.click();
      await fixture.whenStable();
      expect(text()).toContain('Card 2 of 2');
      button(/Undo last answer/)!.click();
      await fixture.whenStable();
      expect(api.undoAnswer).toHaveBeenCalledWith(1);
      expect(text()).toContain('Card 1 of 2');
      expect(text()).toContain('France');
      expect(text()).toContain('New card');
      expect(button(/Undo last answer/)).toBeUndefined();
    });

    it('works with U and from the summary after the last card', async () => {
      api.undoAnswer.mockReturnValue(of({ card: 1, box: 3, next_review: '2026-12-20' }));
      await render([card(1, 'France', 'Paris')]);
      await press(' ');
      await press('1');
      expect(text()).toContain('Day streak');
      expect(button(/Undo last answer/)).toBeTruthy();
      await press('u');
      expect(api.undoAnswer).toHaveBeenCalledWith(1);
      expect(text()).toContain('Card 1 of 1');
      expect(text()).toContain('Box 3');
    });

    it('keeps the session as it is when undoing fails', async () => {
      api.undoAnswer.mockReturnValue(
        throwError(
          () => new HttpErrorResponse({ status: 409, error: { detail: 'Nothing to undo.' } }),
        ),
      );
      await render([card(1, 'France', 'Paris'), card(2, 'Italy', 'Rome')]);
      await press(' ');
      await press('2');
      await press('u');
      expect(text()).toContain('Card 2 of 2');
      expect(text()).toContain('Nothing to undo.');
    });
  });

  it('shows the empty state when nothing is due', async () => {
    await render([]);
    expect(text()).toContain('All caught up');
    expect(text()).toContain('No cards are due today.');
  });

  it('reveals the answer, records answers and shows the summary', async () => {
    await render([card(1, 'France', 'Paris'), card(2, 'Japan', 'Tokyo')]);

    button(/Show answer/)!.click();
    await fixture.whenStable();
    expect(text()).toContain('Paris');

    button(/I knew it/)!.click();
    await fixture.whenStable();
    expect(api.answerCard).toHaveBeenCalledWith(1, true);
    expect(text()).toContain('Card 2 of 2');
    expect(text()).toContain('Moved to box 2, next review');

    button(/Show answer/)!.click();
    await fixture.whenStable();
    button(/I didn't/)!.click();
    await fixture.whenStable();
    expect(api.answerCard).toHaveBeenCalledWith(2, false);
    expect(text()).toContain('1 / 2');
    expect(text()).toContain('You knew 1 and missed 1.');
    // The summary: cards reviewed, percent correct and the streak.
    expect(text()).toContain('50%');
    expect(text()).toContain('Day streak');
    expect(api.getStats).toHaveBeenCalled();
    expect(text()).toMatch(/Day streak\s*4/);
  });

  it('supports Space, 1 and 2 as keyboard shortcuts', async () => {
    await render([card(1, 'France', 'Paris'), card(2, 'Japan', 'Tokyo')]);

    await press('2'); // ignored until the answer is shown
    expect(api.answerCard).not.toHaveBeenCalled();

    await press(' ');
    expect(text()).toContain('Paris');
    await press('2');
    expect(api.answerCard).toHaveBeenLastCalledWith(1, true);

    await press(' ');
    await press('1');
    expect(api.answerCard).toHaveBeenLastCalledWith(2, false);
  });

  it('keeps the card and shows an error when saving an answer fails', async () => {
    api.answerCard.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 500, statusText: 'Server Error' })),
    );
    await render([card(1, 'France', 'Paris')]);
    button(/Show answer/)!.click();
    await fixture.whenStable();
    button(/I knew it/)!.click();
    await fixture.whenStable();

    expect(text()).toContain('Card 1 of 1');
    expect(text()).toContain('Could not save your answer');
    expect(button(/I knew it/)!.disabled).toBe(false);
  });

  it('shows an error with retry when loading fails', async () => {
    api.getReview.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 0, statusText: 'Unknown Error' })),
    );
    fixture = TestBed.createComponent(Review);
    fixture.componentRef.setInput('id', '1');
    await fixture.whenStable();
    expect(button(/Try again|Retry/)).toBeTruthy();
  });
});
