import { expect, test } from '@playwright/test';

import { createDeck, register, REVIEW_LINK } from './helpers';

test('a card hint is hidden until asked for in study and review mode', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Capitals', 'France - Paris');

  await page.getByRole('button', { name: 'Edit card' }).click();
  await page.getByLabel(/Hint/).fill('City of light');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(page.locator('ol.cards')).toContainText('City of light');

  for (const mode of ['Study', REVIEW_LINK]) {
    await page.getByRole('link', { name: mode }).click();
    await expect(page.getByText('France')).toBeVisible();
    await expect(page.getByText('City of light')).toBeHidden();
    await page.getByRole('button', { name: /Show hint/ }).click();
    await expect(page.getByRole('note')).toContainText('City of light');
    await page
      .getByRole('link', { name: /Back to deck/ })
      .first()
      .click();
  }
});
