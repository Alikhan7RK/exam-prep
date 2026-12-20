import { ActivatedRoute } from '@angular/router';

/** The in-app page to open after logging in or registering (`?returnUrl=`), else /decks. */
export function returnUrl(route: ActivatedRoute): string {
  const url = route.snapshot.queryParamMap.get('returnUrl') ?? '';
  // Only paths inside the app: "/share/abc" yes, "//evil.example" or "https://…" no.
  return url.startsWith('/') && !url.startsWith('//') ? url : '/decks';
}
