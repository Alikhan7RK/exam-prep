import { expect, test } from '@playwright/test';

import { createDeck, register } from './helpers';

const NOTES = `Photosynthesis - how plants turn light into energy
- Mitochondria: powerhouse of the cell
Q: What molecule carries genetic information?
A: DNA
This sentence has no structure and is ignored`;

test('register, create a deck from pasted notes and see its cards', async ({ page }) => {
  const username = await register(page);
  await expect(page.getByText(username)).toBeVisible();
  await expect(page.getByText('No decks yet')).toBeVisible();

  await createDeck(page, 'Biology 101', NOTES);
  await expect(page).toHaveTitle('Biology 101 · exam-prep');

  await expect(page.getByRole('heading', { name: '3 cards' })).toBeVisible();
  const cards = page.locator('ol.cards > li');
  await expect(cards).toHaveCount(3);
  await expect(cards.nth(0)).toContainText('Photosynthesis');
  await expect(cards.nth(0)).toContainText('how plants turn light into energy');
  await expect(cards.nth(1)).toContainText('Mitochondria');
  await expect(cards.nth(2)).toContainText('What molecule carries genetic information?');
  await expect(cards.nth(2)).toContainText('DNA');

  // The new deck shows up on the decks list with its card count.
  await page.getByRole('link', { name: 'Decks', exact: true }).click();
  await expect(page.getByRole('link', { name: /Biology 101/ })).toContainText('3 cards');
});

test('deck pages require logging in', async ({ page }) => {
  await page.goto('/decks/new');
  await expect(page).toHaveURL(/\/login\?returnUrl=%2Fdecks%2Fnew/);
  await expect(page.getByRole('heading', { name: 'Log in' })).toBeVisible();
});

test('a deck with unparseable notes shows the parser hint only once', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Prose only', 'This is just a sentence without any card format');

  await expect(page.getByText(/No cards found/)).toBeVisible();
  await expect(page.getByRole('heading', { name: '0 cards' })).toBeVisible();

  // The hint is a one-time message: it must not come back on reload.
  await page.reload();
  await expect(page.getByRole('heading', { name: '0 cards' })).toBeVisible();
  await expect(page.getByText(/No cards found/)).toBeHidden();
});
