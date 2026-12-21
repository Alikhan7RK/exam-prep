import { join } from 'node:path';

import { expect, test } from '@playwright/test';

import { formReady, register, uniqueUsername } from './helpers';

// The small Anki package the backend tests use: 3 basic notes, a cloze note and a note
// with an empty back.
const APKG = join(__dirname, '..', '..', 'backend', 'decks', 'tests', 'fixtures', 'biology.apkg');

test('import an Anki deck package', async ({ page }) => {
  await register(page, uniqueUsername('anki'));
  await page.goto('/decks/new');
  await formReady(page.getByLabel('Title'));
  await page.getByLabel('Import an Anki deck').check();
  await page.getByLabel('Anki deck package (.apkg)').setInputFiles(APKG);
  await page.getByRole('button', { name: 'Create deck & import cards' }).click();

  // Without a title the deck is named after the file.
  await expect(page.getByRole('heading', { level: 1, name: 'biology' })).toBeVisible();
  await expect(page.getByText('Cards imported from Anki: 3. Notes skipped: 2')).toBeVisible();
  await expect(page.locator('ol.cards > li')).toHaveCount(3);
  await expect(page.locator('ol.cards > li').first()).toContainText('Osmosis');
});
