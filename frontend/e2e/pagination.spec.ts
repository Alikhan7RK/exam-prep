import { expect, test } from '@playwright/test';

import { register } from './helpers';

test('load more decks page by page', async ({ page }) => {
  await register(page);

  // Create 23 decks through the API with the logged-in user's token.
  const token = await page.evaluate(() => localStorage.getItem('exam-prep.access'));
  for (let i = 1; i <= 23; i++) {
    const response = await page.request.post('http://localhost:8000/api/decks/', {
      headers: { Authorization: `Bearer ${token}` },
      data: { title: `Deck ${String(i).padStart(2, '0')}` },
    });
    expect(response.ok()).toBeTruthy();
  }

  await page.goto('/decks');
  const decks = page.locator('.deck-list > li > a');
  await expect(decks).toHaveCount(20);
  await expect(page.getByText('Showing 20 of 23 decks')).toBeVisible();
  await expect(decks.first()).toContainText('Deck 23');

  await page.getByRole('button', { name: 'Load more' }).click();
  await expect(decks).toHaveCount(23);
  await expect(decks.last()).toContainText('Deck 01');
  await expect(page.getByRole('button', { name: 'Load more' })).toBeHidden();
});
