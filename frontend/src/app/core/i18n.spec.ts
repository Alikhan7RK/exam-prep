import { clearTranslations } from '@angular/localize';

import {
  LANGUAGE_KEY,
  activeLanguage,
  preferredLanguage,
  startLanguage,
  switchLanguage,
} from './i18n';

describe('i18n', () => {
  afterEach(() => {
    localStorage.clear();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('prefers the saved language', () => {
    localStorage.setItem(LANGUAGE_KEY, 'kk');
    expect(preferredLanguage()).toBe('kk');
  });

  it('falls back to the browser language, then English', () => {
    vi.spyOn(navigator, 'languages', 'get').mockReturnValue(['de-DE', 'ru-RU']);
    expect(preferredLanguage()).toBe('ru');
    vi.spyOn(navigator, 'languages', 'get').mockReturnValue(['de-DE']);
    expect(preferredLanguage()).toBe('en');
  });

  it('ignores an unknown saved value', () => {
    localStorage.setItem(LANGUAGE_KEY, 'xx');
    vi.spyOn(navigator, 'languages', 'get').mockReturnValue([]);
    expect(preferredLanguage()).toBe('en');
  });

  it('loads the translation file and sets the page language', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ locale: 'ru', translations: { greeting: 'Привет' } })),
      );
    vi.stubGlobal('fetch', fetchMock);
    await startLanguage('ru');
    expect(fetchMock).toHaveBeenCalledWith('/i18n/ru.json');
    expect(activeLanguage()).toBe('ru');
    expect(document.documentElement.lang).toBe('ru');
    expect($localize`:@@greeting:Hello`).toBe('Привет');
    clearTranslations();
    await startLanguage('en');
  });

  it('falls back to English when the file is missing', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('', { status: 404 })));
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    await startLanguage('kk');
    expect(activeLanguage()).toBe('en');
    expect(document.documentElement.lang).toBe('en');
  });

  it('saves the choice and reloads only when it changes', () => {
    const reload = vi.fn();
    switchLanguage('en', reload);
    expect(reload).not.toHaveBeenCalled();
    switchLanguage('ru', reload);
    expect(localStorage.getItem(LANGUAGE_KEY)).toBe('ru');
    expect(reload).toHaveBeenCalledOnce();
  });
});
