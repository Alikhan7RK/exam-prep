import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { ApiService } from './api.service';
import { AuthService } from './auth.service';
import { LANGUAGE_KEY } from './i18n';
import { LanguageSync } from './language-sync';
import { UserSettings } from './models';

describe('LanguageSync', () => {
  let api: { getSettings: ReturnType<typeof vi.fn>; updateSettings: ReturnType<typeof vi.fn> };
  const loggedIn = signal(true);
  const reload = vi.fn();

  function start(settings: Partial<UserSettings>): LanguageSync {
    api.getSettings.mockReturnValue(of({ daily_goal: 20, timezone: '', ...settings }));
    const sync = TestBed.inject(LanguageSync);
    sync.reload = reload;
    TestBed.tick();
    return sync;
  }

  beforeEach(() => {
    localStorage.clear();
    reload.mockReset();
    loggedIn.set(true);
    vi.spyOn(navigator, 'languages', 'get').mockReturnValue(['en-US']);
    api = { getSettings: vi.fn(), updateSettings: vi.fn(() => of({})) };
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isLoggedIn: loggedIn } },
      ],
    });
  });

  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('saves the current language on an account that has none', () => {
    start({ language: '' });
    expect(api.updateSettings).toHaveBeenCalledWith({ language: 'en' });
    expect(reload).not.toHaveBeenCalled();
  });

  it("switches to the account's language after signing in", () => {
    start({ language: 'kk' });
    expect(localStorage.getItem(LANGUAGE_KEY)).toBe('kk');
    expect(reload).toHaveBeenCalledOnce();
    expect(api.updateSettings).not.toHaveBeenCalled();
  });

  it('does nothing when the account and the device agree', () => {
    localStorage.setItem(LANGUAGE_KEY, 'ru');
    start({ language: 'ru' });
    expect(reload).not.toHaveBeenCalled();
    expect(api.updateSettings).not.toHaveBeenCalled();
  });

  it('does not ask for settings when signed out', () => {
    loggedIn.set(false);
    start({ language: 'ru' });
    expect(api.getSettings).not.toHaveBeenCalled();
  });

  it('saves a new choice on the account, then reloads', () => {
    const sync = start({ language: 'en' });
    sync.change('ru');
    expect(api.updateSettings).toHaveBeenCalledWith({ language: 'ru' });
    expect(localStorage.getItem(LANGUAGE_KEY)).toBe('ru');
    expect(reload).toHaveBeenCalledOnce();
  });

  it('still switches when saving fails', () => {
    const sync = start({ language: 'en' });
    api.updateSettings.mockReturnValue(throwError(() => new Error('offline')));
    sync.change('kk');
    expect(localStorage.getItem(LANGUAGE_KEY)).toBe('kk');
    expect(reload).toHaveBeenCalledOnce();
  });

  it('only switches locally when signed out', () => {
    loggedIn.set(false);
    const sync = start({});
    sync.change('ru');
    expect(api.updateSettings).not.toHaveBeenCalled();
    expect(reload).toHaveBeenCalledOnce();
  });
});
