import { expect, test } from '@playwright/test';

import { PASSWORD, createDeck, formReady, register, uniqueUsername } from './helpers';

const NOTES = 'Osmosis - movement of water\nMitosis - cell division';

test('share a deck, open the link logged out, log in as someone else and copy it', async ({
  page,
  context,
}) => {
  // A classmate's account to log in with later.
  const classmate = uniqueUsername('classmate');
  const created = await page.request.post('http://localhost:8000/api/auth/register/', {
    data: { username: classmate, password: PASSWORD },
  });
  expect(created.ok()).toBeTruthy();

  const owner = await register(page);
  await createDeck(page, 'Cell biology', NOTES);

  // Turn sharing on and copy the link.
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  const toggle = page.getByRole('switch', { name: 'Share' });
  await expect(toggle).not.toBeChecked();
  await toggle.click();
  await expect(toggle).toBeChecked();
  const showOwner = page.getByLabel('Show my username on the share page');
  await expect(showOwner).not.toBeChecked();
  await showOwner.check();
  await expect(showOwner).toBeChecked();
  const link = await page.getByLabel('Share link').inputValue();
  expect(link).toMatch(/\/share\/[A-Za-z0-9_-]{12}$/);
  await page.getByRole('button', { name: 'Copy link' }).click();
  await expect(page.getByRole('button', { name: 'Copied' })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(link);

  // Logged out, the link shows the deck read-only.
  await page.getByRole('button', { name: 'Log out' }).click();
  await page.goto(link);
  await expect(page.getByRole('heading', { level: 1, name: 'Cell biology' })).toBeVisible();
  await expect(page.getByText(`Shared by ${owner}`)).toBeVisible();
  await expect(page.locator('ol.cards > li')).toHaveCount(2);
  await expect(page.getByText('movement of water')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Edit card' })).toHaveCount(0);

  // Copying asks to log in, and login comes back to the shared deck.
  await page.getByRole('link', { name: 'Log in to copy' }).click();
  await (await formReady(page.getByLabel('Username'))).fill(classmate);
  await page.getByLabel('Password').fill(PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page).toHaveURL(link);

  await page.getByRole('button', { name: 'Copy to my decks' }).click();
  await expect(page).toHaveURL(/\/decks\/\d+$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Cell biology' })).toBeVisible();
  await expect(page.locator('ol.cards > li')).toHaveCount(2);
  await expect(page.getByRole('switch', { name: 'Share' })).not.toBeChecked();
  await expect(page.getByRole('link', { name: 'Review 2 due cards' })).toBeVisible();

  await page.goto('/decks');
  await expect(page.locator('.deck-list > li > a')).toHaveCount(1);
  await expect(page.locator('.deck-list > li > a')).toContainText('Cell biology');
});

test('a deck that is no longer shared cannot be opened from its link', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Private notes', NOTES);
  const toggle = page.getByRole('switch', { name: 'Share' });
  await toggle.click();
  const link = await page.getByLabel('Share link').inputValue();
  await toggle.click();
  await expect(toggle).not.toBeChecked();
  await expect(page.getByLabel('Share link')).toHaveCount(0);

  await page.goto(link);
  await expect(page.getByText("This deck isn't shared")).toBeVisible();
});
