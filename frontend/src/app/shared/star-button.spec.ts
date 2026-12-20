import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { ApiService } from '../core/api.service';
import { StarButton } from './star-button';

describe('StarButton', () => {
  let fixture: ComponentFixture<StarButton>;
  const api = { starCard: vi.fn() };
  const button = () => (fixture.nativeElement as HTMLElement).querySelector('button')!;

  beforeEach(async () => {
    api.starCard.mockReset();
    TestBed.configureTestingModule({
      imports: [StarButton],
      providers: [{ provide: ApiService, useValue: api }],
    });
    fixture = TestBed.createComponent(StarButton);
    fixture.componentRef.setInput('cardId', 4);
    await fixture.whenStable();
  });

  it('stars the card and says so to screen readers', async () => {
    api.starCard.mockReturnValue(of({ card: 4, starred: true }));
    const changes: boolean[] = [];
    fixture.componentInstance.starred.subscribe((v) => changes.push(v));
    expect(button().getAttribute('aria-pressed')).toBe('false');
    expect(button().getAttribute('aria-label')).toBe('Star card');
    button().click();
    await fixture.whenStable();
    expect(api.starCard).toHaveBeenCalledWith(4, true);
    expect(button().getAttribute('aria-pressed')).toBe('true');
    expect(button().getAttribute('aria-label')).toBe('Unstar card');
    expect(changes).toContain(true);
  });

  it('unstars a starred card', async () => {
    api.starCard.mockReturnValue(of({ card: 4, starred: false }));
    fixture.componentRef.setInput('starred', true);
    await fixture.whenStable();
    button().click();
    await fixture.whenStable();
    expect(api.starCard).toHaveBeenCalledWith(4, false);
    expect(button().getAttribute('aria-pressed')).toBe('false');
  });

  it('puts the star back when saving fails', async () => {
    api.starCard.mockReturnValue(throwError(() => new Error('offline')));
    button().click();
    await fixture.whenStable();
    expect(button().getAttribute('aria-pressed')).toBe('false');
  });
});
