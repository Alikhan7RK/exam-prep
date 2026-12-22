import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Settings } from './settings';

describe('Settings review session size', () => {
  let fixture: ComponentFixture<Settings>;
  const api = { getSettings: vi.fn(() => of({ daily_goal: 20, timezone: '' })) };
  const radios = () =>
    Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll<HTMLInputElement>(
        'input[name="review-size"]',
      ),
    );

  beforeEach(async () => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [Settings],
      providers: [{ provide: ApiService, useValue: api }],
    });
    fixture = TestBed.createComponent(Settings);
    await fixture.whenStable();
  });

  it('offers 10, 20 or all, with all chosen by default', () => {
    expect(radios().map((r) => r.parentElement?.textContent?.trim())).toEqual([
      '10 cards',
      '20 cards',
      'All due cards',
    ]);
    expect(radios()[2].checked).toBe(true);
  });

  it('saves the choice at once', async () => {
    radios()[0].click();
    await fixture.whenStable();
    expect(localStorage.getItem('exam-prep.review-size')).toBe('10');
    expect(radios()[0].checked).toBe(true);
    expect((fixture.nativeElement as HTMLElement).textContent).toContain('Saved ✓');
  });
});

describe('Settings review method', () => {
  let fixture: ComponentFixture<Settings>;
  const api = {
    getSettings: vi.fn(() => of({ daily_goal: 20, timezone: '', algorithm: 'leitner' })),
    updateSettings: vi.fn((changes: { algorithm: string }) =>
      of({ daily_goal: 20, timezone: '', algorithm: changes.algorithm }),
    ),
  };
  const radios = () =>
    Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll<HTMLInputElement>(
        'input[name="algorithm"]',
      ),
    );

  beforeEach(async () => {
    api.updateSettings.mockClear();
    TestBed.configureTestingModule({
      imports: [Settings],
      providers: [{ provide: ApiService, useValue: api }],
    });
    fixture = TestBed.createComponent(Settings);
    await fixture.whenStable();
  });

  it('explains both methods, with Leitner chosen by default', () => {
    expect(radios().map((r) => r.value)).toEqual(['leitner', 'sm2']);
    expect(radios()[0].checked).toBe(true);
    const text = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(text).toContain('1, 2, 4, 7 and then 14 days');
    expect(text).toContain('Again, Hard, Good or Easy');
  });

  it('saves SM-2 on the account as soon as it is picked', async () => {
    radios()[1].click();
    await fixture.whenStable();
    expect(api.updateSettings).toHaveBeenCalledWith({ algorithm: 'sm2' });
    expect(radios()[1].checked).toBe(true);
    expect((fixture.nativeElement as HTMLElement).textContent).toContain('Saved ✓');
  });
});
