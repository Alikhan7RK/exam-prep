import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Observable, of, throwError } from 'rxjs';

import { API_URL } from './api.service';
import { authInterceptor } from './auth.interceptor';
import { AuthService } from './auth.service';

class FakeAuth {
  token: string | null = 'access-1';
  refresh = vi.fn((): Observable<string> => of('access-2'));
  logout = vi.fn();
}

describe('authInterceptor', () => {
  let client: HttpClient;
  let http: HttpTestingController;
  let auth: FakeAuth;

  beforeEach(() => {
    auth = new FakeAuth();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: auth },
      ],
    });
    client = TestBed.inject(HttpClient);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('adds the bearer token to API requests', () => {
    client.get(`${API_URL}/decks/`).subscribe();
    const req = http.expectOne(`${API_URL}/decks/`);
    expect(req.request.headers.get('Authorization')).toBe('Bearer access-1');
    req.flush([]);
  });

  it('does not send the token to other hosts', () => {
    client.get('https://example.com/data.json').subscribe();
    const req = http.expectOne('https://example.com/data.json');
    expect(req.request.headers.has('Authorization')).toBe(false);
    req.flush({});
  });

  it('does not send the token to login, register or refresh', () => {
    for (const path of ['login', 'register', 'refresh']) {
      client.post(`${API_URL}/auth/${path}/`, {}).subscribe();
      const req = http.expectOne(`${API_URL}/auth/${path}/`);
      expect(req.request.headers.has('Authorization')).toBe(false);
      req.flush({});
    }
  });

  it('sends the token to the other auth endpoints', () => {
    for (const path of ['me', 'settings', 'password']) {
      client.get(`${API_URL}/auth/${path}/`).subscribe();
      const req = http.expectOne(`${API_URL}/auth/${path}/`);
      expect(req.request.headers.get('Authorization')).toBe('Bearer access-1');
      req.flush({});
    }
  });

  it('sends requests unchanged when logged out', () => {
    auth.token = null;
    client.get(`${API_URL}/decks/`).subscribe({ error: () => undefined });
    const req = http.expectOne(`${API_URL}/decks/`);
    expect(req.request.headers.has('Authorization')).toBe(false);
    req.flush({}, { status: 401, statusText: 'Unauthorized' });
    expect(auth.refresh).not.toHaveBeenCalled();
  });

  it('refreshes the token once on 401 and retries the request', () => {
    let body: unknown;
    client.get(`${API_URL}/decks/`).subscribe((b) => (body = b));

    http
      .expectOne(`${API_URL}/decks/`)
      .flush({ detail: 'expired' }, { status: 401, statusText: 'Unauthorized' });
    expect(auth.refresh).toHaveBeenCalledTimes(1);

    const retry = http.expectOne(`${API_URL}/decks/`);
    expect(retry.request.headers.get('Authorization')).toBe('Bearer access-2');
    retry.flush(['ok']);
    expect(body).toEqual(['ok']);
    expect(auth.logout).not.toHaveBeenCalled();
  });

  it('logs out when the refresh fails', () => {
    auth.refresh.mockReturnValue(throwError(() => new Error('refresh expired')));
    let error: unknown;
    client.get(`${API_URL}/decks/`).subscribe({ error: (e) => (error = e) });

    http
      .expectOne(`${API_URL}/decks/`)
      .flush({ detail: 'expired' }, { status: 401, statusText: 'Unauthorized' });

    expect(auth.logout).toHaveBeenCalledTimes(1);
    expect((error as Error).message).toBe('refresh expired');
  });

  it('passes other errors through without refreshing', () => {
    let status = 0;
    client.get(`${API_URL}/decks/1/`).subscribe({ error: (e) => (status = e.status) });
    http.expectOne(`${API_URL}/decks/1/`).flush({}, { status: 404, statusText: 'Not Found' });
    expect(status).toBe(404);
    expect(auth.refresh).not.toHaveBeenCalled();
  });
});
