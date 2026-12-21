import en from '../../../public/i18n/en.json';
import kk from '../../../public/i18n/kk.json';
import ru from '../../../public/i18n/ru.json';

/** Placeholders such as {$INTERPOLATION} and {$START_LINK}, in order of appearance, sorted. */
function placeholders(text: string): string[] {
  return (text.match(/\{\$[A-Za-z0-9_]+\}/g) ?? []).sort();
}

const translations: Record<string, { locale: string; translations: Record<string, string> }> = {
  ru,
  kk,
};

describe('translation files', () => {
  const source = en.translations as Record<string, string>;

  for (const [language, file] of Object.entries(translations)) {
    describe(language, () => {
      it('is for its own locale', () => {
        expect(file.locale).toBe(language);
      });

      it('translates every English message and nothing else', () => {
        expect(Object.keys(file.translations).sort()).toEqual(Object.keys(source).sort());
      });

      it('keeps every placeholder and plural', () => {
        for (const [id, text] of Object.entries(source)) {
          const translated = file.translations[id];
          expect(placeholders(translated), id).toEqual(placeholders(text));
          if (text.includes('VAR_PLURAL')) {
            expect(translated, id).toMatch(/^\{VAR_PLURAL, plural, .*other \{.*\}\}$/s);
          }
          expect(translated.trim(), id).not.toBe('');
        }
      });
    });
  }
});
