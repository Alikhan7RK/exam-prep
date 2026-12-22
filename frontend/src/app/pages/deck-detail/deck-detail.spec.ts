import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Card, Deck, Stats } from '../../core/models';
import { DeckDetail } from './deck-detail';
import { DeckStats } from './deck-stats';

const deck = (due_count: number): Deck => ({
  id: 7,
  title: 'Biology',
  description: '',
  tags: [],
  created_at: '2026-12-19T10:00:00Z',
  card_count: 3,
  due_count,
  is_public: false,
  show_owner: false,
  share_slug: 'AbCdEfGh1234',
});

const cards: Card[] = [1, 2, 3].map((id) => ({
  id,
  deck: 7,
  question: `Question ${id}`,
  answer: `Answer ${id}`,
  hint: '',
}));

const deckStats: DeckStats = {
  deck: 7,
  total_cards: 3,
  new_cards: 1,
  boxes: { '1': 1, '2': 0, '3': 1, '4': 0, '5': 0 },
  reviewed_30d: 4,
  accuracy_30d: 0.75,
  accuracy: Array.from({ length: 30 }, (_, i) => ({
    date: `2026-11-${String(i + 1).padStart(2, '0')}`,
    reviewed: i === 29 ? 4 : 0,
    correct: i === 29 ? 3 : 0,
    accuracy: i === 29 ? 0.75 : null,
  })),
  hardest: [
    { id: 2, question: 'Question 2', answer: 'Answer 2', box: 1, correct_count: 0, wrong_count: 1 },
  ],
};

describe('DeckDetail', () => {
  let fixture: ComponentFixture<DeckDetail>;
  const api = {
    getDeck: vi.fn(),
    getDeckCards: vi.fn(() => of(cards)),
    getStats: vi.fn(() => of({ decks: [] } as unknown as Stats)),
    getDeckStats: vi.fn(() => of(deckStats)),
    getReview: vi.fn(),
    updateDeck: vi.fn(),
    regenerateShareLink: vi.fn(),
    updateCard: vi.fn(),
    deleteCard: vi.fn(),
    getDeckChoices: vi.fn(),
    bulkDeleteCards: vi.fn(),
  };

  const text = () => (fixture.nativeElement as HTMLElement).textContent ?? '';

  async function render(due: number, isPublic = false): Promise<void> {
    api.getDeck.mockReturnValue(of({ ...deck(due), is_public: isPublic }));
    fixture = TestBed.createComponent(DeckDetail);
    fixture.componentRef.setInput('id', '7');
    await fixture.whenStable();
  }

  beforeEach(() => {
    api.getReview.mockReset();
    api.getDeck.mockReset();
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

  it('offers a starred-only review when cards are starred', async () => {
    api.getDeckCards.mockReturnValueOnce(of([{ ...cards[0], starred: true }, cards[1]]));
    await render(2);
    const link = (fixture.nativeElement as HTMLElement).querySelector<HTMLAnchorElement>(
      'a.starred-review',
    );
    expect(link?.textContent).toContain('Review starred only (1)');
    expect(link?.getAttribute('href')).toBe('/decks/7/review?starred=1');
  });

  it('has no starred-only review without starred cards', async () => {
    await render(2);
    expect((fixture.nativeElement as HTMLElement).querySelector('a.starred-review')).toBeNull();
  });

  describe('card search', () => {
    const el = () => fixture.nativeElement as HTMLElement;
    const shown = () => Array.from(el().querySelectorAll('ol.cards > li strong'));
    async function search(query: string): Promise<void> {
      const box = el().querySelector<HTMLInputElement>('input[aria-label="Search cards"]')!;
      box.value = query;
      box.dispatchEvent(new Event('input'));
      await fixture.whenStable();
    }

    it('filters the cards by every word, in question or answer, ignoring case', async () => {
      await render(2);
      expect(shown()).toHaveLength(3);
      await search('answer 2');
      expect(shown().map((s) => s.textContent?.trim())).toEqual(['Question 2']);
      expect(el().textContent).toContain('1 of 3 cards match');
      await search('QUESTION');
      expect(shown()).toHaveLength(3);
    });

    it('says when nothing matches and can clear the search', async () => {
      await render(2);
      await search('mitochondria');
      expect(shown()).toHaveLength(0);
      expect(el().textContent).toContain('0 of 3 cards match');
      expect(el().textContent).not.toContain('No cards yet');
      Array.from(el().querySelectorAll('button'))
        .find((b) => b.textContent?.includes('Clear search'))!
        .click();
      await fixture.whenStable();
      expect(shown()).toHaveLength(3);
    });
  });

  describe('counts after changing cards', () => {
    const el = () => fixture.nativeElement as HTMLElement;

    it('refreshes the due count after a card is deleted', async () => {
      vi.spyOn(window, 'confirm').mockReturnValue(true);
      api.deleteCard.mockReturnValue(of(undefined));
      await render(3);
      api.getDeck.mockReturnValue(of({ ...deck(2), card_count: 2 }));
      el().querySelector<HTMLButtonElement>('button[aria-label="Delete card"]')!.click();
      await fixture.whenStable();
      expect(api.deleteCard).toHaveBeenCalledWith(1);
      expect(api.getDeck).toHaveBeenCalledTimes(2);
      expect(text()).toContain('Review 2 due cards');
      expect(text()).toContain('2 cards');
    });

    it('refreshes the counts after a card is edited', async () => {
      api.updateCard.mockReturnValue(of({ ...cards[0], answer: 'New answer' }));
      await render(3);
      api.getDeck.mockReturnValue(of(deck(1)));
      el().querySelector<HTMLButtonElement>('button[aria-label="Edit card"]')!.click();
      await fixture.whenStable();
      el().querySelector<HTMLFormElement>('form.edit-form')!.requestSubmit();
      await fixture.whenStable();
      expect(api.updateCard).toHaveBeenCalled();
      expect(api.getDeck).toHaveBeenCalledTimes(2);
      expect(text()).toContain('Review 1 due card');
    });
  });

  describe('sharing', () => {
    const el = () => fixture.nativeElement as HTMLElement;
    const toggle = () => el().querySelector<HTMLInputElement>('input[role="switch"]')!;
    const link = () => el().querySelector<HTMLInputElement>('input[aria-label="Share link"]');

    it('saves the language of the cards as soon as it is picked', async () => {
      api.updateDeck.mockReturnValue(of({ ...deck(2), language: 'kk' }));
      await render(2);
      const select = el().querySelector<HTMLSelectElement>('.deck-language select')!;
      expect(Array.from(select.options).map((o) => o.textContent?.trim())).toEqual([
        'Not set',
        'English',
        'Русский',
        'Қазақша',
        'Other',
      ]);
      select.value = 'kk';
      select.dispatchEvent(new Event('change'));
      await fixture.whenStable();
      expect(api.updateDeck).toHaveBeenCalledWith(7, { language: 'kk' });
      expect(select.value).toBe('kk');
    });

    it('is off by default with no link shown', async () => {
      await render(2);
      expect(toggle().checked).toBe(false);
      expect(link()).toBeNull();
      expect(el().textContent).toContain('Only you can see this deck.');
    });

    it('turns sharing on and shows the link', async () => {
      api.updateDeck.mockReturnValue(of({ ...deck(2), is_public: true }));
      await render(2);
      toggle().click();
      await fixture.whenStable();
      expect(api.updateDeck).toHaveBeenCalledWith(7, { is_public: true });
      expect(toggle().checked).toBe(true);
      expect(link()?.value).toBe(`${location.origin}/share/AbCdEfGh1234`);
    });

    it('copies the link to the clipboard', async () => {
      const writeText = vi.fn(() => Promise.resolve());
      Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
      await render(2, true);
      const button = Array.from(el().querySelectorAll('button')).find((b) =>
        b.textContent?.includes('Copy link'),
      )!;
      button.click();
      await fixture.whenStable();
      expect(writeText).toHaveBeenCalledWith(`${location.origin}/share/AbCdEfGh1234`);
      expect(el().textContent).toContain('Copied');
    });

    const button = (label: string) =>
      Array.from(el().querySelectorAll('button')).find((b) => b.textContent?.trim() === label);

    it('asks before making a new link, and Cancel keeps the old one', async () => {
      await render(2, true);
      button('New link')!.click();
      await fixture.whenStable();
      expect(el().textContent).toContain('The current link stops working');
      expect(api.regenerateShareLink).not.toHaveBeenCalled();
      button('Cancel')!.click();
      await fixture.whenStable();
      expect(api.regenerateShareLink).not.toHaveBeenCalled();
      expect(button('New link')).toBeTruthy();
    });

    it('shows the new link after confirming', async () => {
      api.regenerateShareLink.mockReturnValue(
        of({ ...deck(2), is_public: true, share_slug: 'NewSlug98765' }),
      );
      await render(2, true);
      button('New link')!.click();
      await fixture.whenStable();
      button('Make new link')!.click();
      await fixture.whenStable();
      expect(api.regenerateShareLink).toHaveBeenCalledWith(7);
      expect(link()?.value).toBe(`${location.origin}/share/NewSlug98765`);
      expect(el().textContent).toContain('The old link no longer works');
    });

    it('shows the username on the share page only after opting in', async () => {
      api.updateDeck.mockReturnValue(of({ ...deck(2), is_public: true, show_owner: true }));
      await render(2, true);
      const box = el().querySelector<HTMLInputElement>('.show-owner input')!;
      expect(box.checked).toBe(false);
      box.click();
      await fixture.whenStable();
      expect(api.updateDeck).toHaveBeenCalledWith(7, { show_owner: true });
      expect(el().querySelector<HTMLInputElement>('.show-owner input')!.checked).toBe(true);
    });

    it('offers no new link while the deck is private', async () => {
      await render(2);
      expect(button('New link')).toBeUndefined();
    });
  });

  it('shows the deck stats and reloads them after a card is deleted', async () => {
    api.getDeck.mockReturnValue(of(deck(1)));
    api.deleteCard.mockReturnValue(of(undefined));
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    fixture = TestBed.createComponent(DeckDetail);
    fixture.componentRef.setInput('id', '7');
    await fixture.whenStable();
    const stats = (fixture.nativeElement as HTMLElement).querySelector('app-deck-stats')!;
    expect(stats.textContent).toContain('Progress in this deck');
    expect(stats.textContent).toContain('75%');
    expect(stats.querySelector('.hardest li')?.textContent).toContain('Question 2');
    expect(api.getDeckStats).toHaveBeenCalledWith(7);
    const calls = api.getDeckStats.mock.calls.length;
    (fixture.nativeElement as HTMLElement)
      .querySelector<HTMLButtonElement>('button[aria-label="Delete card"]')!
      .click();
    await fixture.whenStable();
    expect(api.getDeckStats.mock.calls.length).toBe(calls + 1);
  });

  it('moves a card to another of your decks', async () => {
    api.getDeckChoices.mockReturnValue(
      of([
        deck(0),
        { ...deck(0), id: 9, title: 'Chemistry' },
        { ...deck(0), id: 11, title: 'Art' },
      ]),
    );
    api.updateCard.mockReturnValue(of({ ...cards[1], deck: 11 }));
    await render(1);
    const el = fixture.nativeElement as HTMLElement;
    el.querySelectorAll<HTMLButtonElement>('button[aria-label="Move to deck"]')[1].click();
    await fixture.whenStable();
    const select = el.querySelector<HTMLSelectElement>('.move-form select')!;
    // The deck the card is in is not offered.
    expect(Array.from(select.options).map((o) => o.textContent?.trim())).toEqual([
      'Chemistry',
      'Art',
    ]);
    select.value = '11';
    select.dispatchEvent(new Event('change'));
    el.querySelector<HTMLButtonElement>('.move-form button[type="submit"]')!.click();
    await fixture.whenStable();
    expect(api.updateCard).toHaveBeenCalledWith(2, { deck: 11 });
    expect(el.querySelector('ol.cards')?.textContent).not.toContain('Question 2');
    expect(el.querySelector('.moved')?.textContent).toContain('Moved “Question 2” to Art.');
  });

  it('deletes the selected cards in select mode', async () => {
    api.bulkDeleteCards.mockReturnValue(of({ deleted: 2 }));
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    await render(1);
    const el = fixture.nativeElement as HTMLElement;
    const select = Array.from(el.querySelectorAll('button')).find(
      (b) => b.textContent?.trim() === 'Select',
    )!;
    select.click();
    await fixture.whenStable();
    const deleteButton = () =>
      Array.from(el.querySelectorAll<HTMLButtonElement>('.select-bar button')).find((b) =>
        b.textContent?.includes('Delete selected'),
      )!;
    expect(deleteButton().disabled).toBe(true);
    const checks = el.querySelectorAll<HTMLInputElement>('input.card-check');
    expect(checks.length).toBe(3);
    for (const check of [checks[0], checks[2]]) {
      check.checked = true;
      check.dispatchEvent(new Event('change'));
    }
    await fixture.whenStable();
    expect(el.querySelector('.select-count')?.textContent).toContain('2 cards selected');
    deleteButton().click();
    await fixture.whenStable();
    expect(api.bulkDeleteCards).toHaveBeenCalledWith(7, [1, 3]);
    expect(el.querySelectorAll('ol.cards > li').length).toBe(1);
    expect(text()).toContain('Question 2');
    expect(el.querySelector('.select-bar')).toBeNull();
  });
});
