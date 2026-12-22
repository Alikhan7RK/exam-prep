import { TestBed } from '@angular/core/testing';

import { SpeakButton, spokenSide, voiceFor } from './speak-button';

class FakeUtterance {
  lang = '';
  voice: unknown = null;
  onend: (() => void) | null = null;
  onerror: (() => void) | null = null;
  constructor(public text: string) {}
}

const voice = (lang: string) => ({ lang, name: lang }) as SpeechSynthesisVoice;

describe('voiceFor', () => {
  const voices = [voice('en-GB'), voice('en-US'), voice('ru-RU'), voice('kk_KZ')];

  it('prefers the exact language, then any voice of the same language', () => {
    expect(voiceFor('en-US', voices)?.lang).toBe('en-US');
    expect(voiceFor('ru-RU', voices)?.lang).toBe('ru-RU');
    expect(voiceFor('kk-KZ', voices)?.lang).toBe('kk_KZ');
    expect(voiceFor('de-DE', voices)).toBeUndefined();
  });
});

describe('spokenSide', () => {
  it('reads the question with blanks as pauses, or the answer', () => {
    const card = { question: 'The {{mitochondria}} makes energy', answer: 'mitochondria' };
    expect(spokenSide(card, false)).toBe('The … makes energy');
    expect(spokenSide(card, true)).toBe('mitochondria');
  });
});

describe('SpeakButton', () => {
  const synth = {
    speak: vi.fn(),
    cancel: vi.fn(),
    getVoices: vi.fn(() => [voice('ru-RU'), voice('en-US')]),
  };

  beforeEach(() => {
    synth.speak.mockClear();
    synth.cancel.mockClear();
    vi.stubGlobal('speechSynthesis', synth);
    vi.stubGlobal('SpeechSynthesisUtterance', FakeUtterance);
  });

  afterEach(() => vi.unstubAllGlobals());

  function render(text: string, language: string) {
    const fixture = TestBed.createComponent(SpeakButton);
    fixture.componentRef.setInput('text', text);
    fixture.componentRef.setInput('language', language);
    fixture.detectChanges();
    return fixture;
  }

  it('reads the text in the deck language, and stops on a second click', () => {
    const fixture = render('Привет', 'ru');
    const button = (fixture.nativeElement as HTMLElement).querySelector('button')!;
    expect(button.getAttribute('aria-label')).toBe('Read aloud');

    button.click();
    fixture.detectChanges();
    const utterance = synth.speak.mock.calls[0][0] as FakeUtterance;
    expect(utterance.text).toBe('Привет');
    expect(utterance.lang).toBe('ru-RU');
    expect((utterance.voice as SpeechSynthesisVoice).lang).toBe('ru-RU');
    expect(button.getAttribute('aria-pressed')).toBe('true');
    expect(button.getAttribute('aria-label')).toBe('Stop reading');

    button.click();
    fixture.detectChanges();
    expect(synth.speak).toHaveBeenCalledTimes(1);
    expect(button.getAttribute('aria-pressed')).toBe('false');
  });

  it('uses the default voice for decks without a language', () => {
    const fixture = render('Hola', 'other');
    (fixture.nativeElement as HTMLElement).querySelector('button')!.click();
    const utterance = synth.speak.mock.calls[0][0] as FakeUtterance;
    expect(utterance.lang).toBe('');
    expect(utterance.voice).toBeNull();
  });

  it('is not shown without speech synthesis', () => {
    vi.unstubAllGlobals();
    const original = Object.getOwnPropertyDescriptor(window, 'speechSynthesis');
    // jsdom has no speechSynthesis.
    expect(original).toBeUndefined();
    const fixture = render('Hello', 'en');
    expect((fixture.nativeElement as HTMLElement).querySelector('button')).toBeNull();
  });
});
