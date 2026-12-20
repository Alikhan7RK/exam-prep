import { reviewSize, saveReviewSize, takeSession } from './review-size';

describe('review size', () => {
  beforeEach(() => localStorage.clear());

  it('defaults to all due cards', () => {
    expect(reviewSize()).toBe(0);
    localStorage.setItem('exam-prep.review-size', 'junk');
    expect(reviewSize()).toBe(0);
  });

  it('remembers 10 or 20', () => {
    saveReviewSize(10);
    expect(reviewSize()).toBe(10);
    saveReviewSize(20);
    expect(reviewSize()).toBe(20);
    saveReviewSize(0);
    expect(reviewSize()).toBe(0);
  });

  it('takes the first cards of a session', () => {
    const cards = Array.from({ length: 25 }, (_, i) => i);
    expect(takeSession(cards, 10)).toHaveLength(10);
    expect(takeSession(cards, 20)).toEqual(cards.slice(0, 20));
    expect(takeSession(cards, 0)).toHaveLength(25);
    expect(takeSession([1, 2], 10)).toEqual([1, 2]);
  });
});
