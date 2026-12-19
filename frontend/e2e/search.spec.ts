import { expect, test } from '@playwright/test';

import { register } from './helpers';

test('search finds decks that are not loaded yet', async ({ page }) => {
  await register(page);
  const token = await page.evaluate(() => localStorage.getItem('exam-prep.access'));
  const create = async (data: object) => {
    const response = await page.request.post('http://localhost:8000/api/decks/', {
      headers: { Authorization: `Bearer ${token}` },
      data,
    });
    expect(response.ok()).toBeTruthy();
  };
  // The oldest deck ends up on page 2 of the list.
  await create({ title: 'Organic chemistry', tags: ['midterm'] });
  for (let i = 1; i <= 21; i++) {
    await create({ title: `Deck ${String(i).padStart(2, '0')}` });
  }

  await page.goto('/decks');
  const decks = page.locator('.deck-list > li > a');
  await expect(decks).toHaveCount(20);
  await expect(page.getByText('Organic chemistry')).toBeHidden();

  const search = page.getByLabel('Search decks');
  await search.fill('chemistry');
  await expect(decks).toHaveCount(1);
  await expect(decks).toContainText('Organic chemistry');

  // Tags are searched too.
  await search.fill('midterm');
  await expect(decks).toHaveCount(1);
  await expect(decks).toContainText('Organic chemistry');

  await search.fill('nothing like this');
  await expect(page.getByText('No decks match “nothing like this”.')).toBeVisible();
  await expect(search).toBeFocused();
  await page.getByRole('button', { name: 'Clear search' }).click();
  await expect(decks).toHaveCount(20);
});
