import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { SharedDeck } from '../../core/models';
import { SharedDeckPage } from './shared-deck';

const shared: SharedDeck = {
  slug: 'AbCdEfGh1234',
  title: 'Biology',
  description: 'Lecture 3',
  tags: ['bio'],
  owner: 'alice',
  created_at: '2026-12-19T10:00:00Z',
  card_count: 2,
  cards: [
    { question: 'Cell', answer: 'unit of life', hint: 'small' },
    { question: 'DNA', answer: 'genetic code', hint: '' },
  ],
};

describe('SharedDeckPage', () => {
  let fixture: ComponentFixture<SharedDeckPage>;
  const loggedIn = signal(false);
  const api = { getSharedDeck: vi.fn(), copySharedDeck: vi.fn() };

  const el = () => fixture.nativeElement as HTMLElement;
  const text = () => el().textContent ?? '';

  async function render(): Promise<void> {
    fixture = TestBed.createComponent(SharedDeckPage);
    fixture.componentRef.setInput('slug', 'AbCdEfGh1234');
    await fixture.whenStable();
  }

  beforeEach(() => {
    loggedIn.set(false);
    api.getSharedDeck.mockReset().mockReturnValue(of(shared));
    api.copySharedDeck.mockReset();
    TestBed.configureTestingModule({
      imports: [SharedDeckPage],
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isLoggedIn: loggedIn } },
      ],
    });
  });

  it('leaves out the owner when they did not choose to show it', async () => {
    api.getSharedDeck.mockReturnValue(of({ ...shared, owner: null }));
    await render();
    expect(text()).toContain('2 cards');
    expect(text()).not.toContain('Shared by');
    expect(text()).not.toContain('null');
  });

  it('shows the deck and its cards read-only', async () => {
    await render();
    expect(api.getSharedDeck).toHaveBeenCalledWith('AbCdEfGh1234');
    expect(text()).toContain('Biology');
    expect(text()).toContain('Shared by alice');
    expect(text()).toContain('2 cards');
    expect(el().querySelectorAll('ol.cards > li')).toHaveLength(2);
    expect(text()).toContain('unit of life');
    expect(el().querySelector('button[aria-label="Edit card"], input, textarea')).toBeNull();
  });

  it('asks a visitor to log in, coming back to this page afterwards', async () => {
    await render();
    const login = el().querySelector<HTMLAnchorElement>('a[href^="/login"]');
    expect(login?.textContent).toContain('Log in to copy');
    expect(decodeURIComponent(login!.href)).toContain('returnUrl=/share/AbCdEfGh1234');
    expect(el().querySelector('a[href^="/register"]')?.textContent).toContain('Create an account');
    expect(text()).not.toContain('Copy to my decks');
  });

  it('copies the deck for a logged-in user and opens the copy', async () => {
    loggedIn.set(true);
    api.copySharedDeck.mockReturnValue(of({ id: 42 }));
    await render();
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const button = Array.from(el().querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Copy to my decks'),
    )!;
    button.click();
    await fixture.whenStable();
    expect(api.copySharedDeck).toHaveBeenCalledWith('AbCdEfGh1234');
    expect(navigate).toHaveBeenCalledWith(['/decks', 42]);
  });

  it('explains a private or unknown deck', async () => {
    api.getSharedDeck.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 404, statusText: 'Not Found' })),
    );
    await render();
    expect(text()).toContain("This deck isn't shared");
  });
});
