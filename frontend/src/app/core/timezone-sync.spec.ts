import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { ApiService } from './api.service';
import { AuthService } from './auth.service';
import { browserTimeZone } from './browser-time-zone';
import { UserSettings } from './models';
import { TimezoneSync } from './timezone-sync';

describe('TimezoneSync', () => {
  let api: { getSettings: ReturnType<typeof vi.fn>; updateSettings: ReturnType<typeof vi.fn> };
  const loggedIn = signal(true);

  function start(settings: UserSettings): void {
    api.getSettings.mockReturnValue(of(settings));
    TestBed.inject(TimezoneSync);
    TestBed.tick();
  }

  beforeEach(() => {
    loggedIn.set(true);
    api = {
      getSettings: vi.fn(),
      updateSettings: vi.fn(() => of({ daily_goal: 20, timezone: 'Asia/Qyzylorda' })),
    };
    vi.spyOn(Intl.DateTimeFormat.prototype, 'resolvedOptions').mockReturnValue({
      timeZone: 'Asia/Qyzylorda',
    } as Intl.ResolvedDateTimeFormatOptions);
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isLoggedIn: loggedIn } },
      ],
    });
  });

  afterEach(() => vi.restoreAllMocks());

  it('reads the browser time zone', () => {
    expect(browserTimeZone()).toBe('Asia/Qyzylorda');
  });

  it('saves the browser time zone when the user has none', () => {
    start({ daily_goal: 20, timezone: '', language: 'en', algorithm: 'leitner' });
    expect(api.updateSettings).toHaveBeenCalledWith({ timezone: 'Asia/Qyzylorda' });
  });

  it('keeps a time zone the user already chose', () => {
    start({ daily_goal: 20, timezone: 'Europe/Berlin', language: 'en', algorithm: 'leitner' });
    expect(api.getSettings).toHaveBeenCalledTimes(1);
    expect(api.updateSettings).not.toHaveBeenCalled();
  });

  it('does nothing while logged out and syncs after login', () => {
    loggedIn.set(false);
    start({ daily_goal: 20, timezone: '', language: 'en', algorithm: 'leitner' });
    expect(api.getSettings).not.toHaveBeenCalled();

    loggedIn.set(true);
    TestBed.tick();
    expect(api.updateSettings).toHaveBeenCalledTimes(1);
  });

  it('ignores errors loading the settings', () => {
    api.getSettings.mockReturnValue(throwError(() => new Error('offline')));
    TestBed.inject(TimezoneSync);
    expect(() => TestBed.tick()).not.toThrow();
    expect(api.updateSettings).not.toHaveBeenCalled();
  });
});
