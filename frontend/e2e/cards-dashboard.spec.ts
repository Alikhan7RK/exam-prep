import { Page, expect, test } from '@playwright/test';

import { createDeck, register, REVIEW_LINK } from './helpers';

const tile = (page: Page, label: string) =>
  page.locator('.tile', { has: page.getByText(label, { exact: true }) }).locator('.value');

const boxCount = (page: Page, box: number) =>
  page.locator('.bars li', { hasText: `Box ${box}` }).locator('.bar-value');

test('edit and delete cards, then the dashboard shows the right counts', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Chemistry', 'H2O - water\nNaCl - salt\nCO2 - carbon dioxide');
  const cards = page.locator('ol.cards > li');
  await expect(cards).toHaveCount(3);

  // Edit the first card.
  await cards.nth(0).getByRole('button', { name: 'Edit card' }).click();
  await page.getByLabel('Question').fill('Formula of water?');
  await page.getByLabel('Answer').fill('H2O');
  await page.getByLabel(/Hint/).fill('Two hydrogens');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(cards.nth(0)).toContainText('Formula of water?');
  await expect(cards.nth(0)).toContainText('Two hydrogens');
  await expect(cards.nth(0)).toContainText('H2O');

  // Empty text is refused.
  await cards.nth(1).getByRole('button', { name: 'Edit card' }).click();
  await page.getByLabel('Answer').fill('   ');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('Question and answer cannot be empty.')).toBeVisible();
  await page.getByRole('button', { name: 'Cancel' }).click();

  // Delete the second card (confirm the dialog).
  page.once('dialog', (dialog) => dialog.accept());
  await cards.nth(1).getByRole('button', { name: 'Delete card' }).click();
  await expect(cards).toHaveCount(2);
  await expect(page.getByRole('heading', { name: '2 cards' })).toBeVisible();
  await expect(page.locator('ol.cards')).not.toContainText('NaCl');

  // Changes are saved on the server.
  await page.reload();
  await expect(cards).toHaveCount(2);
  await expect(cards.nth(0)).toContainText('Formula of water?');

  // Review one card correctly so it moves to box 2.
  await page.getByRole('link', { name: REVIEW_LINK }).click();
  await page.getByRole('button', { name: 'Show answer' }).click();
  await page.getByRole('button', { name: /I knew it/ }).click();
  await expect(page.getByText('Card 2 of 2')).toBeVisible();

  await page.getByRole('link', { name: 'Dashboard' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
  await expect(tile(page, 'Decks')).toHaveText('1');
  await expect(tile(page, 'Cards')).toHaveText('2');
  await expect(tile(page, 'Cards due today')).toHaveText('1');
  await expect(tile(page, 'New cards')).toHaveText('1');
  await expect(boxCount(page, 1)).toHaveText('0');
  await expect(boxCount(page, 2)).toHaveText('1');
  await expect(boxCount(page, 5)).toHaveText('0');
});
