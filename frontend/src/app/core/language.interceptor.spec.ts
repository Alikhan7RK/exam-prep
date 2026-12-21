import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { API_URL } from './api.service';
import { startLanguage } from './i18n';
import { languageInterceptor } from './language.interceptor';

describe('languageInterceptor', () => {
  let http: HttpClient;
  let backend: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([languageInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    http = TestBed.inject(HttpClient);
    backend = TestBed.inject(HttpTestingController);
  });

  afterEach(async () => {
    backend.verify();
    vi.unstubAllGlobals();
    await startLanguage('en');
  });

  it('sends the UI language to the API', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ translations: {} }))),
    );
    await startLanguage('ru');
    http.get(`${API_URL}/decks/`).subscribe();
    expect(backend.expectOne(`${API_URL}/decks/`).request.headers.get('Accept-Language')).toBe(
      'ru',
    );
  });

  it('sends English by default', () => {
    http.get(`${API_URL}/stats/`).subscribe();
    expect(backend.expectOne(`${API_URL}/stats/`).request.headers.get('Accept-Language')).toBe(
      'en',
    );
  });

  it('leaves other addresses alone', () => {
    http.get('/i18n/kk.json').subscribe();
    expect(backend.expectOne('/i18n/kk.json').request.headers.has('Accept-Language')).toBe(false);
  });
});
