import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Card, Deck, Stats } from '../../core/models';
import { DeckDetail } from './deck-detail';

const deck = (due_count: number): Deck => ({
  id: 7,
  title: 'Biology',
  description: '',
  tags: [],
  created_at: '2026-12-19T10:00:00Z',
  card_count: 3,
  due_count,
});

const cards: Card[] = [1, 2, 3].map((id) => ({
  id,
  deck: 7,
  question: `Question ${id}`,
  answer: `Answer ${id}`,
  hint: '',
}));

describe('DeckDetail', () => {
  let fixture: ComponentFixture<DeckDetail>;
  const api = {
    getDeck: vi.fn(),
    getDeckCards: vi.fn(() => of(cards)),
    getStats: vi.fn(() => of({ decks: [] } as unknown as Stats)),
    getReview: vi.fn(),
  };

  const text = () => (fixture.nativeElement as HTMLElement).textContent ?? '';

  async function render(due: number): Promise<void> {
    api.getDeck.mockReturnValue(of(deck(due)));
    fixture = TestBed.createComponent(DeckDetail);
    fixture.componentRef.setInput('id', '7');
    await fixture.whenStable();
  }

  beforeEach(() => {
    api.getReview.mockReset();
    TestBed.configureTestingModule({
      imports: [DeckDetail],
      providers: [provideRouter([]), { provide: ApiService, useValue: api }],
    });
  });

  it('takes the due count from the deck response without asking the review endpoint', async () => {
    await render(2);
    expect(api.getDeck).toHaveBeenCalledWith(7);
    expect(api.getReview).not.toHaveBeenCalled();
    expect(text()).toContain('Review 2 due cards');
    expect(text()).toContain('cards are due for review today');
  });

  it('says one card in the singular', async () => {
    await render(1);
    expect(text()).toContain('Review 1 due card');
    expect(text()).toContain('card is due for review today');
  });

  it('makes studying the main action when nothing is due', async () => {
    await render(0);
    expect(api.getReview).not.toHaveBeenCalled();
    expect(text()).toContain('Nothing due today');
    expect(text()).toContain('Check for due cards');
    expect(text()).not.toContain('Review 0');
  });
});
