import { HttpEventType, HttpInterceptorFn } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { tap } from 'rxjs';

import { API_URL } from './api.service';

/** How long the first API call may take before the "waking up" note appears. */
export const WAKE_NOTICE_DELAY_MS = 5000;

/**
 * Notices a cold start: the free hosting plan puts the API to sleep, and the
 * first request then waits until the server has started. If no API call has
 * been answered WAKE_NOTICE_DELAY_MS after the first one began, `waking` turns
 * on, and it turns off for good once any answer arrives.
 */
@Injectable({ providedIn: 'root' })
export class ServerWake {
  readonly waking = signal(false);
  private answered = false;
  private timer: ReturnType<typeof setTimeout> | undefined;

  requestStarted(): void {
    if (this.answered || this.timer !== undefined) return;
    this.timer = setTimeout(() => this.waking.set(true), WAKE_NOTICE_DELAY_MS);
  }

  /** The server could not be reached: hide the note, and time the next call afresh. */
  requestFailed(): void {
    if (this.answered) return;
    clearTimeout(this.timer);
    this.timer = undefined;
    this.waking.set(false);
  }

  responseArrived(): void {
    this.answered = true;
    clearTimeout(this.timer);
    this.waking.set(false);
  }
}

/** Tells ServerWake when API calls start and when the server first answers. */
export const serverWakeInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith(API_URL)) return next(req);
  const wake = inject(ServerWake);
  wake.requestStarted();
  return next(req).pipe(
    tap({
      next: (event) => {
        if (event.type === HttpEventType.Response) wake.responseArrived();
      },
      // An error status is an answer too; status 0 means the server was not reached.
      error: (error: { status?: number }) => {
        if (error.status) wake.responseArrived();
        else wake.requestFailed();
      },
    }),
  );
};
