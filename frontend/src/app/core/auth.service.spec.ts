import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';

import { API_URL } from './api.service';
import { AuthService } from './auth.service';

describe('AuthService', () => {
  let auth: AuthService;
  let http: HttpTestingController;
  let navigate: ReturnType<typeof vi.fn>;

  function setup(): void {
    navigate = vi.fn();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: Router, useValue: { navigate } },
      ],
    });
    auth = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  }

  beforeEach(() => localStorage.clear());
  afterEach(() => {
    http.verify();
    vi.restoreAllMocks();
  });

  it('starts logged out when nothing is stored', () => {
    setup();
    expect(auth.isLoggedIn()).toBe(false);
    expect(auth.token).toBeNull();
    expect(auth.username()).toBeNull();
  });

  it('restores the session from localStorage', () => {
    localStorage.setItem('exam-prep.access', 'stored-access');
    localStorage.setItem('exam-prep.username', 'alice');
    setup();
    expect(auth.isLoggedIn()).toBe(true);
    expect(auth.token).toBe('stored-access');
    expect(auth.username()).toBe('alice');
  });

  it('logs in and stores both tokens and the username', () => {
    setup();
    let done = false;
    auth.login('alice', 'secret').subscribe(() => (done = true));

    const req = http.expectOne(`${API_URL}/auth/login/`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ username: 'alice', password: 'secret' });
    req.flush({ access: 'a1', refresh: 'r1' });

    expect(done).toBe(true);
    expect(auth.isLoggedIn()).toBe(true);
    expect(auth.token).toBe('a1');
    expect(auth.username()).toBe('alice');
    expect(localStorage.getItem('exam-prep.refresh')).toBe('r1');
  });

  it('stores nothing when login fails', () => {
    setup();
    let failed = false;
    auth.login('alice', 'wrong').subscribe({ error: () => (failed = true) });
    http
      .expectOne(`${API_URL}/auth/login/`)
      .flush({ detail: 'No active account' }, { status: 401, statusText: 'Unauthorized' });

    expect(failed).toBe(true);
    expect(auth.isLoggedIn()).toBe(false);
    expect(localStorage.getItem('exam-prep.access')).toBeNull();
  });

  it('registers with the browser time zone and then logs in with the same credentials', () => {
    vi.spyOn(Intl.DateTimeFormat.prototype, 'resolvedOptions').mockReturnValue({
      timeZone: 'Asia/Qyzylorda',
    } as Intl.ResolvedDateTimeFormatOptions);
    setup();
    auth.register({ username: 'bob', password: 'pw12345678' }).subscribe();

    const register = http.expectOne(`${API_URL}/auth/register/`);
    expect(register.request.body).toEqual({
      username: 'bob',
      password: 'pw12345678',
      timezone: 'Asia/Qyzylorda',
    });
    register.flush({ id: 1, username: 'bob' }, { status: 201, statusText: 'Created' });

    const login = http.expectOne(`${API_URL}/auth/login/`);
    expect(login.request.body).toEqual({ username: 'bob', password: 'pw12345678' });
    login.flush({ access: 'a', refresh: 'r' });
    expect(auth.username()).toBe('bob');
  });

  it('refreshes the access token with the stored refresh token', () => {
    localStorage.setItem('exam-prep.access', 'old');
    localStorage.setItem('exam-prep.refresh', 'r1');
    setup();
    let fresh = '';
    auth.refresh().subscribe((token) => (fresh = token));

    const req = http.expectOne(`${API_URL}/auth/refresh/`);
    expect(req.request.body).toEqual({ refresh: 'r1' });
    req.flush({ access: 'new' });

    expect(fresh).toBe('new');
    expect(auth.token).toBe('new');
    expect(localStorage.getItem('exam-prep.access')).toBe('new');
  });

  it('logout clears the session and goes to the login page', () => {
    localStorage.setItem('exam-prep.access', 'a');
    localStorage.setItem('exam-prep.refresh', 'r');
    localStorage.setItem('exam-prep.username', 'alice');
    setup();
    auth.logout();

    expect(auth.isLoggedIn()).toBe(false);
    expect(auth.username()).toBeNull();
    expect(localStorage.length).toBe(0);
    expect(navigate).toHaveBeenCalledWith(['/login']);
  });
});
