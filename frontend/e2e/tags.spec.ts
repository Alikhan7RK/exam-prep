import { expect, test } from '@playwright/test';

import { formReady, register, uniqueUsername } from './helpers';

test('tag decks and filter the decks list by tag', async ({ page }) => {
  await register(page, uniqueUsername('tags'));

  for (const [title, tags] of [
    ['Cell biology', 'Biology, midterm'],
    ['World history', 'history'],
  ]) {
    await page.goto('/decks/new');
    await formReady(page.getByLabel('Title'));
    await page.getByLabel('Title').fill(title);
    await page.getByLabel(/Tags/).fill(tags);
    await page.getByRole('button', { name: /create/i }).click();
    await expect(page.getByRole('heading', { name: title })).toBeVisible();
  }

  // Tags are shown on the deck page and can be edited there.
  await page.getByRole('button', { name: 'Edit tags' }).click();
  const tagsInput = page.getByLabel('Tags, separated by commas');
  await expect(tagsInput).toHaveValue('history');
  await tagsInput.fill('history, midterm');
  await page.getByRole('button', { name: 'Save tags' }).click();
  await expect(page.getByRole('link', { name: '#midterm' })).toBeVisible();

  // Clicking a tag lists only the decks with that tag.
  await page.getByRole('link', { name: '#history' }).click();
  await expect(page).toHaveURL(/\?tag=history/);
  const decks = page.locator('.deck-list > li > a');
  await expect(decks).toHaveCount(1);
  await expect(decks).toContainText('World history');

  await page.getByRole('link', { name: 'Show decks tagged midterm' }).click();
  await expect(decks).toHaveCount(2);

  await page.getByRole('link', { name: 'Show all decks' }).click();
  await expect(page).not.toHaveURL(/tag=/);
  await expect(decks).toHaveCount(2);
});
