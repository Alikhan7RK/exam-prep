import { HttpErrorResponse } from '@angular/common/http';

/** A short, human message for a failed API call. */
export function httpErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof HttpErrorResponse) {
    if (error.status === 0) {
      return $localize`Can't reach the server. Is the backend running on port 8000?`;
    }
    if (error.status === 429) {
      return $localize`Too many attempts. Please wait a minute and try again.`;
    }
    if (error.status === 404) {
      return $localize`Not found. It may have been deleted.`;
    }
    if (typeof error.error?.detail === 'string') {
      return error.error.detail;
    }
  }
  return fallback;
}
