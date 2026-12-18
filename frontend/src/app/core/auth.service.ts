import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, map, switchMap, tap } from 'rxjs';

import { API_URL } from './api.service';
import { browserTimeZone } from './browser-time-zone';

interface TokenPair {
  access: string;
  refresh: string;
}

export interface RegisterData {
  username: string;
  email?: string;
  password: string;
}

const ACCESS_KEY = 'exam-prep.access';
const REFRESH_KEY = 'exam-prep.refresh';
const USERNAME_KEY = 'exam-prep.username';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);

  private readonly accessToken = signal<string | null>(localStorage.getItem(ACCESS_KEY));
  readonly username = signal<string | null>(localStorage.getItem(USERNAME_KEY));
  readonly isLoggedIn = computed(() => this.accessToken() !== null);

  get token(): string | null {
    return this.accessToken();
  }

  login(username: string, password: string): Observable<void> {
    return this.http.post<TokenPair>(`${API_URL}/auth/login/`, { username, password }).pipe(
      tap((tokens) => this.store(tokens, username)),
      map(() => undefined),
    );
  }

  register(data: RegisterData): Observable<void> {
    // The browser's time zone decides when the new user's study days start.
    const timezone = browserTimeZone();
    return this.http
      .post(`${API_URL}/auth/register/`, timezone ? { ...data, timezone } : data)
      .pipe(switchMap(() => this.login(data.username, data.password)));
  }

  /** Exchange the refresh token for a new access token. */
  refresh(): Observable<string> {
    const refresh = localStorage.getItem(REFRESH_KEY);
    return this.http.post<{ access: string }>(`${API_URL}/auth/refresh/`, { refresh }).pipe(
      map(({ access }) => {
        localStorage.setItem(ACCESS_KEY, access);
        this.accessToken.set(access);
        return access;
      }),
    );
  }

  logout(): void {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USERNAME_KEY);
    this.accessToken.set(null);
    this.username.set(null);
    this.router.navigate(['/login']);
  }

  private store(tokens: TokenPair, username: string): void {
    localStorage.setItem(ACCESS_KEY, tokens.access);
    localStorage.setItem(REFRESH_KEY, tokens.refresh);
    localStorage.setItem(USERNAME_KEY, username);
    this.accessToken.set(tokens.access);
    this.username.set(username);
  }
}
