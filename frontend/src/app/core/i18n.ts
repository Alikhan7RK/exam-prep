import { registerLocaleData } from '@angular/common';
import { loadTranslations } from '@angular/localize';

/**
 * UI languages. English is the source language: its text lives in the templates and code
 * (marked with i18n attributes and $localize). Russian and Kazakh are loaded at startup from
 * public/i18n/<code>.json, before the app boots, because Angular reads translated text when
 * a component is first created. Changing the language therefore reloads the page.
 */
export type Language = 'en' | 'ru' | 'kk';

export interface LanguageOption {
  code: Language;
  /** The language's own name, e.g. Русский. */
  name: string;
  /** Short label for the navbar. */
  short: string;
}

export const LANGUAGES: readonly LanguageOption[] = [
  { code: 'en', name: 'English', short: 'EN' },
  { code: 'ru', name: 'Русский', short: 'RU' },
  { code: 'kk', name: 'Қазақша', short: 'KZ' },
];

export const LANGUAGE_KEY = 'exam-prep.language';

export function isLanguage(value: unknown): value is Language {
  return LANGUAGES.some((language) => language.code === value);
}

/** The saved language, else the first browser language we have, else English. */
export function preferredLanguage(): Language {
  const saved = localStorage.getItem(LANGUAGE_KEY);
  if (isLanguage(saved)) return saved;
  for (const tag of navigator.languages ?? []) {
    const code = tag.toLowerCase().split('-')[0];
    if (isLanguage(code)) return code;
  }
  return 'en';
}

let active: Language = 'en';

/** The language the app was started in. */
export function activeLanguage(): Language {
  return active;
}

function localeData(language: Language): Promise<{ default: unknown[] }> | null {
  switch (language) {
    case 'ru':
      return import('@angular/common/locales/ru');
    case 'kk':
      return import('@angular/common/locales/kk');
    default:
      return null;
  }
}

/**
 * Loads a language's translations and locale data (dates, numbers, plural rules).
 * Falls back to English if the translation file cannot be fetched.
 */
export async function startLanguage(language: Language): Promise<void> {
  document.documentElement.lang = language;
  active = language;
  if (language === 'en') return;
  try {
    const [response, locale] = await Promise.all([
      fetch(`/i18n/${language}.json`),
      localeData(language),
    ]);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const file = (await response.json()) as { translations?: Record<string, string> };
    loadTranslations(file.translations ?? {});
    if (locale) registerLocaleData(locale.default, language);
    $localize.locale = language;
  } catch (error) {
    console.error(`Could not load the ${language} translation, using English`, error);
    document.documentElement.lang = 'en';
    active = 'en';
  }
}

/** Saves the choice and restarts the app in that language. */
export function switchLanguage(
  language: Language,
  reload: () => void = () => location.reload(),
): void {
  if (!isLanguage(language)) return;
  localStorage.setItem(LANGUAGE_KEY, language);
  if (language !== active) reload();
}

export type PluralForms = Partial<Record<Intl.LDMLPluralRule, string>> & { other: string };

/**
 * The form of a counted phrase for `count` in the current language: English uses one and
 * other, Russian also few and many. Give every form as its own $localize message (with its
 * own @@id), so each language can translate the forms it needs.
 */
export function plural(count: number, forms: PluralForms): string {
  return forms[new Intl.PluralRules(active).select(count)] ?? forms.other;
}
