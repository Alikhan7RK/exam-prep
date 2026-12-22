import { Component, OnDestroy, input, signal } from '@angular/core';

import { DeckLanguage } from '../core/models';
import { Icon } from './icon';

/** BCP 47 tags for the browser's speech voices; other or unset decks use the default voice. */
const VOICE_LANGUAGES: Partial<Record<DeckLanguage, string>> = {
  en: 'en-US',
  ru: 'ru-RU',
  kk: 'kk-KZ',
};

/** The installed voice for a language, if there is one (e.g. "kk" finds "kk-KZ"). */
export function voiceFor(language: string, voices: SpeechSynthesisVoice[]) {
  const base = language.split('-')[0].toLowerCase();
  return (
    voices.find((v) => v.lang.toLowerCase() === language.toLowerCase()) ??
    voices.find((v) => v.lang.toLowerCase().split(/[-_]/)[0] === base)
  );
}

/** What to read for the side of a card on screen; a fill-in blank is read as a pause. */
export function spokenSide(card: { question: string; answer: string }, answerSide: boolean) {
  return answerSide ? card.answer : card.question.replace(/\{\{.+?\}\}/g, '…');
}

/**
 * Reads `text` aloud with the browser's speech synthesis, in the deck's language.
 * Hidden in browsers without speech synthesis.
 */
@Component({
  selector: 'app-speak-button',
  imports: [Icon],
  template: `
    @if (supported) {
      <button
        type="button"
        class="speak"
        [class.on]="speaking()"
        [attr.aria-pressed]="speaking()"
        [attr.aria-label]="speaking() ? labels.stop : labels.read"
        [title]="speaking() ? labels.stop : labels.read"
        (click)="toggle($event)"
      >
        <app-icon name="speaker" [size]="20" />
      </button>
    }
  `,
  styles: `
    :host {
      display: inline-flex;
    }
    .speak {
      min-width: 40px;
      min-height: 40px;
      padding: 0;
      color: var(--muted);
      background: none;
      border: 1px solid transparent;
    }
    .speak:hover {
      color: var(--primary);
      background: var(--surface-2);
    }
    .speak.on {
      color: var(--primary);
    }
  `,
})
export class SpeakButton implements OnDestroy {
  readonly text = input.required<string>();
  readonly language = input<DeckLanguage | undefined>('');

  protected readonly supported = typeof window !== 'undefined' && 'speechSynthesis' in window;
  protected readonly speaking = signal(false);
  protected readonly labels = {
    read: $localize`Read aloud`,
    stop: $localize`Stop reading`,
  };

  protected toggle(event: Event): void {
    event.stopPropagation(); // the card under the button must not flip
    const synth = window.speechSynthesis;
    synth.cancel();
    if (this.speaking()) {
      this.speaking.set(false);
      return;
    }
    const utterance = new SpeechSynthesisUtterance(this.text());
    const lang = VOICE_LANGUAGES[this.language() ?? ''];
    if (lang) {
      utterance.lang = lang;
      const voice = voiceFor(lang, synth.getVoices());
      if (voice) utterance.voice = voice;
    }
    utterance.onend = utterance.onerror = () => this.speaking.set(false);
    this.speaking.set(true);
    synth.speak(utterance);
  }

  ngOnDestroy(): void {
    if (this.speaking()) window.speechSynthesis?.cancel();
  }
}
