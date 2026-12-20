import { Injectable, computed, signal } from '@angular/core';

/** Chromium's install event (not in the DOM typings): https://developer.mozilla.org/docs/Web/API/BeforeInstallPromptEvent */
export interface BeforeInstallPromptEvent extends Event {
  prompt(): Promise<void>;
  readonly userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

// Listening starts when this module loads, before the app has started, so an event the
// browser fires early is not missed. Browsers without the event never show the button.
const deferred = signal<BeforeInstallPromptEvent | null>(null);
if (typeof window !== 'undefined') {
  window.addEventListener('beforeinstallprompt', (event) => {
    event.preventDefault(); // keep the browser's own mini-infobar away; the navbar offers it
    deferred.set(event as BeforeInstallPromptEvent);
  });
  window.addEventListener('appinstalled', () => deferred.set(null));
}

/** "Install app": offered only while the browser says the app can be installed. */
@Injectable({ providedIn: 'root' })
export class InstallPrompt {
  readonly available = computed(() => deferred() !== null);

  /** Show the browser's install dialog. The event can be used once, so the button goes away. */
  async install(): Promise<void> {
    const event = deferred();
    if (!event) return;
    deferred.set(null);
    await event.prompt();
    await event.userChoice;
  }
}
