import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { Navbar } from './navbar';

/** A stand-in for Chromium's beforeinstallprompt event. */
function installEvent() {
  const event = new Event('beforeinstallprompt', { cancelable: true }) as Event & {
    prompt: ReturnType<typeof vi.fn>;
    userChoice: Promise<{ outcome: string }>;
  };
  event.prompt = vi.fn(() => Promise.resolve());
  event.userChoice = Promise.resolve({ outcome: 'accepted' });
  return event;
}

describe('Navbar install button', () => {
  let fixture: ComponentFixture<Navbar>;
  const button = () =>
    Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Install app'),
    );

  beforeEach(async () => {
    window.dispatchEvent(new Event('appinstalled')); // start without a saved event
    TestBed.configureTestingModule({ imports: [Navbar], providers: [provideRouter([])] });
    fixture = TestBed.createComponent(Navbar);
    await fixture.whenStable();
  });

  it('is hidden when the browser does not offer installing', () => {
    expect(button()).toBeUndefined();
  });

  it('appears when the browser offers installing, and opens its dialog', async () => {
    const event = installEvent();
    window.dispatchEvent(event);
    await fixture.whenStable();
    expect(event.defaultPrevented).toBe(true);
    button()!.click();
    await fixture.whenStable();
    expect(event.prompt).toHaveBeenCalled();
    expect(button()).toBeUndefined(); // the event can only be used once
  });

  it('goes away once the app is installed', async () => {
    window.dispatchEvent(installEvent());
    await fixture.whenStable();
    expect(button()).toBeDefined();
    window.dispatchEvent(new Event('appinstalled'));
    await fixture.whenStable();
    expect(button()).toBeUndefined();
  });
});
