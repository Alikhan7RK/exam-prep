import { expect, test } from '@playwright/test';

import { register } from './helpers';

test('an unknown address shows the 404 page with a way home', async ({ page }) => {
  await page.goto('/no/such/page');
  await expect(page).toHaveTitle('Page not found · exam-prep');
  await expect(page.getByRole('heading', { level: 1, name: 'Page not found' })).toBeVisible();

  await page.getByRole('link', { name: 'Go to the home page' }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(
    page.getByRole('heading', { name: 'Turn lecture notes into flashcards' }),
  ).toBeVisible();
});

test('logged-in users are offered their decks from the 404 page', async ({ page }) => {
  await register(page);
  await page.goto('/decks/1/nothing-here');
  await expect(page.getByRole('heading', { level: 1, name: 'Page not found' })).toBeVisible();

  await page.getByRole('link', { name: 'Go to your decks' }).click();
  await expect(page.getByRole('heading', { name: 'Your decks' })).toBeVisible();
});
