import { expect, test } from '@playwright/test';

import { formReady, register, uniqueUsername } from './helpers';

test('import a Quizlet export with custom separators', async ({ page }) => {
  await register(page, uniqueUsername('quizlet'));
  await page.goto('/decks/new');
  await (await formReady(page.getByLabel('Title'))).fill('Chemistry');
  await page.getByLabel('Import from Quizlet').check();

  await page
    .getByLabel('Text exported from Quizlet')
    .fill('H2O - Water;NaCl - Table salt;Incomplete row;CO2 - Carbon dioxide');
  await page
    .getByRole('group', { name: 'Between term and definition' })
    .getByLabel('Custom')
    .check();
  await page.getByRole('group', { name: 'Between cards' }).getByLabel('Semicolon').check();
  await expect(page.getByRole('status').filter({ hasText: 'found' })).toHaveText('3 cards found');

  await page.getByRole('button', { name: 'Create deck & import cards' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Chemistry' })).toBeVisible();
  await expect(page.getByText('Cards imported: 3. Rows skipped: 1')).toBeVisible();
  const cards = page.locator('ol.cards > li');
  await expect(cards).toHaveCount(3);
  await expect(cards.first()).toContainText('H2O');
  await expect(cards.first()).toContainText('Water');
});
