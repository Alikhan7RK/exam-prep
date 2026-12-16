import { expect, test } from '@playwright/test';

import { createDeck, register } from './helpers';

test('duplicate a deck opens a copy with the same cards', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Chemistry', 'H2O - water\nNaCl - salt');
  const originalUrl = page.url();

  await page.getByRole('button', { name: 'Duplicate deck' }).click();
  await expect(page.getByRole('heading', { name: 'Chemistry (copy)' })).toBeVisible();
  expect(page.url()).not.toBe(originalUrl);
  await expect(page.getByRole('heading', { name: '2 cards' })).toBeVisible();
  await expect(page.locator('ol.cards')).toContainText('NaCl');

  await page.getByRole('link', { name: 'Decks', exact: true }).click();
  await expect(page.locator('.deck-list > li > a')).toHaveCount(2);
});
