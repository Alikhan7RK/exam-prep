import { ActivatedRoute, convertToParamMap } from '@angular/router';

import { returnUrl } from './return-url';

const route = (query: Record<string, string>) =>
  ({ snapshot: { queryParamMap: convertToParamMap(query) } }) as unknown as ActivatedRoute;

describe('returnUrl', () => {
  it('returns an in-app path', () => {
    expect(returnUrl(route({ returnUrl: '/share/AbC123' }))).toBe('/share/AbC123');
  });

  it('falls back to the decks list', () => {
    expect(returnUrl(route({}))).toBe('/decks');
  });

  it('ignores addresses outside the app', () => {
    expect(returnUrl(route({ returnUrl: '//evil.example' }))).toBe('/decks');
    expect(returnUrl(route({ returnUrl: 'https://evil.example' }))).toBe('/decks');
  });
});
