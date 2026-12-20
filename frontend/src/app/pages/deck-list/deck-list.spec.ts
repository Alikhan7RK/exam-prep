import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { NEVER, of } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Deck } from '../../core/models';
import { DeckList } from './deck-list';

const deck = (id: number, title: string, card_count: number, due_count: number): Deck => ({
  id,
  title,
  description: '',
  tags: [],
  created_at: '2026-12-19T10:00:00Z',
  card_count,
  due_count,
  is_public: false,
  show_owner: false,
  share_slug: `slug${id}`,
});

describe('DeckList', () => {
  let fixture: ComponentFixture<DeckList>;
  const api = { getDecks: vi.fn(), getReview: vi.fn() };

  const item = (title: string) =>
    Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('.deck-list > li')).find(
      (li) => li.querySelector('.title')?.textContent?.trim() === title,
    )?.textContent ?? '';

  beforeEach(async () => {
    api.getDecks.mockReset().mockReturnValue(
      of({
        count: 3,
        next: null,
        previous: null,
        results: [deck(1, 'Physics', 12, 5), deck(2, 'Chemistry', 4, 0), deck(3, 'Empty', 0, 0)],
      }),
    );
    api.getReview.mockReset();
    TestBed.configureTestingModule({
      imports: [DeckList],
      providers: [provideRouter([]), { provide: ApiService, useValue: api }],
    });
    fixture = TestBed.createComponent(DeckList);
    await fixture.whenStable();
  });

  it('shows the due badge from the list response without asking each deck', () => {
    expect(api.getDecks).toHaveBeenCalledTimes(1);
    expect(api.getReview).not.toHaveBeenCalled();
    expect(item('Physics')).toContain('12 cards');
    expect(item('Physics')).toContain('5 due today');
  });

  it('sorts by most due first, keeping newest first among ties', async () => {
    api.getDecks.mockReturnValue(
      of({
        count: 4,
        next: null,
        previous: null,
        results: [
          deck(4, 'Latest', 3, 1),
          deck(5, 'History', 20, 9),
          deck(6, 'Maths', 8, 1),
          deck(7, 'Oldest', 2, 0),
        ],
      }),
    );
    fixture = TestBed.createComponent(DeckList);
    await fixture.whenStable();
    const select = (fixture.nativeElement as HTMLElement).querySelector<HTMLSelectElement>(
      'select[aria-label="Sort decks"]',
    )!;
    select.value = 'due';
    select.dispatchEvent(new Event('change'));
    await fixture.whenStable();
    const titles = Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll('.deck-list > li .title'),
    ).map((t) => t.textContent?.trim());
    expect(titles).toEqual(['History', 'Latest', 'Maths', 'Oldest']);
  });

  it('marks a deck with nothing due as up to date, and an empty deck as neither', () => {
    expect(item('Chemistry')).toContain('Up to date');
    expect(item('Chemistry')).not.toContain('due today');
    expect(item('Empty')).toContain('0 cards');
    expect(item('Empty')).not.toContain('Up to date');
  });

  it('shows placeholder deck cards instead of a spinner while the first page loads', async () => {
    api.getDecks.mockReturnValue(NEVER);
    fixture = TestBed.createComponent(DeckList);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('[role="status"]')?.textContent).toContain('Loading decks');
    expect(el.querySelectorAll('.skeleton-deck')).toHaveLength(6);
    expect(el.querySelector('.spinner')).toBeNull();
  });
});
