import { DeckLanguage } from '../core/models';

/** The languages a deck's cards can be in, as the deck pages offer them. */
export const DECK_LANGUAGES: readonly { code: DeckLanguage; label: string }[] = [
  { code: '', label: $localize`Not set` },
  { code: 'en', label: 'English' },
  { code: 'ru', label: 'Русский' },
  { code: 'kk', label: 'Қазақша' },
  { code: 'other', label: $localize`Other` },
];
