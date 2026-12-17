import { HttpErrorResponse, HttpInterceptorFn, HttpRequest } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, switchMap, throwError } from 'rxjs';

import { API_URL } from './api.service';
import { AuthService } from './auth.service';

/** Endpoints that work without a token (and must not trigger a token refresh). */
const PUBLIC_AUTH_URLS = ['login', 'register', 'refresh'].map((path) => `${API_URL}/auth/${path}/`);

const withToken = (req: HttpRequest<unknown>, token: string) =>
  req.clone({ setHeaders: { Authorization: `Bearer ${token}` } });

/**
 * Adds the JWT to API requests. When the access token has expired, it is
 * refreshed once and the request retried; if that fails the user is logged out.
 */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const token = auth.token;
  const isApi = req.url.startsWith(API_URL);
  const isAuthCall = PUBLIC_AUTH_URLS.includes(req.url);

  if (!isApi || isAuthCall || !token) {
    return next(req);
  }

  return next(withToken(req, token)).pipe(
    catchError((error: HttpErrorResponse) => {
      if (error.status !== 401) {
        return throwError(() => error);
      }
      return auth.refresh().pipe(
        catchError((refreshError) => {
          auth.logout();
          return throwError(() => refreshError);
        }),
        switchMap((fresh) => next(withToken(req, fresh))),
      );
    }),
  );
};
