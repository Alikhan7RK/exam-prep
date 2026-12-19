import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { API_URL } from './api.service';
import { ServerWake, WAKE_NOTICE_DELAY_MS, serverWakeInterceptor } from './server-wake';

describe('serverWakeInterceptor', () => {
  let client: HttpClient;
  let http: HttpTestingController;
  let wake: ServerWake;

  beforeEach(() => {
    vi.useFakeTimers();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([serverWakeInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    client = TestBed.inject(HttpClient);
    http = TestBed.inject(HttpTestingController);
    wake = TestBed.inject(ServerWake);
  });

  afterEach(() => {
    http.verify();
    vi.useRealTimers();
  });

  it('stays quiet when the first call is answered within 5 seconds', () => {
    client.get(`${API_URL}/decks/`).subscribe();
    vi.advanceTimersByTime(WAKE_NOTICE_DELAY_MS - 1);
    http.expectOne(`${API_URL}/decks/`).flush({});
    vi.advanceTimersByTime(10_000);
    expect(wake.waking()).toBe(false);
  });

  it('shows the notice after 5 seconds and hides it when the server answers', () => {
    client.get(`${API_URL}/decks/`).subscribe();
    vi.advanceTimersByTime(WAKE_NOTICE_DELAY_MS);
    expect(wake.waking()).toBe(true);
    http.expectOne(`${API_URL}/decks/`).flush({});
    expect(wake.waking()).toBe(false);
  });

  it('counts an error status as the server being awake', () => {
    client.get(`${API_URL}/decks/`).subscribe({ error: () => undefined });
    vi.advanceTimersByTime(WAKE_NOTICE_DELAY_MS);
    http.expectOne(`${API_URL}/decks/`).flush({}, { status: 500, statusText: 'Server Error' });
    expect(wake.waking()).toBe(false);
  });

  it('hides the notice when the server cannot be reached, and times the retry afresh', () => {
    client.get(`${API_URL}/decks/`).subscribe({ error: () => undefined });
    vi.advanceTimersByTime(WAKE_NOTICE_DELAY_MS);
    http.expectOne(`${API_URL}/decks/`).error(new ProgressEvent('error'), { status: 0 });
    expect(wake.waking()).toBe(false);
    client.get(`${API_URL}/decks/`).subscribe();
    vi.advanceTimersByTime(WAKE_NOTICE_DELAY_MS);
    expect(wake.waking()).toBe(true);
    http.expectOne(`${API_URL}/decks/`).flush({});
    expect(wake.waking()).toBe(false);
  });

  it('only times the first calls: later slow calls do not show the notice', () => {
    client.get(`${API_URL}/decks/`).subscribe();
    http.expectOne(`${API_URL}/decks/`).flush({});
    client.get(`${API_URL}/stats/`).subscribe();
    vi.advanceTimersByTime(WAKE_NOTICE_DELAY_MS * 3);
    expect(wake.waking()).toBe(false);
    http.expectOne(`${API_URL}/stats/`).flush({});
  });

  it('ignores requests that are not for the API', () => {
    client.get('/assets/thing.json').subscribe();
    vi.advanceTimersByTime(WAKE_NOTICE_DELAY_MS * 2);
    expect(wake.waking()).toBe(false);
    http.expectOne('/assets/thing.json').flush({});
  });
});
