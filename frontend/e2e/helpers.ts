import { Locator, Page, expect } from '@playwright/test';

export const PASSWORD = 'E2e-Strong-Pass-42';

/** The deck page's main button: "Review 3 due cards", or "Review due cards" before the count loads. */
export const REVIEW_LINK = /^Review (\d+ )?due cards?$/;

/** A username that is unique for every call. */
export function uniqueUsername(prefix = 'user'): string {
  return `${prefix}_${Date.now()}_${Math.floor(Math.random() * 10_000)}`;
}

/**
 * Wait until Angular has bound its form control to `field`.
 *
 * The router inserts a page's DOM before the first change detection runs (in
 * this zoneless app that can be a frame later, longer on slow CI machines).
 * That first pass writes the form's initial value into the inputs, so text
 * typed before it would be overwritten.
 */
export async function formReady(field: Locator): Promise<Locator> {
  await expect(field).toHaveClass(/\bng-untouched\b/);
  return field;
}

/** Register a new account through the UI; ends logged in on the decks page. */
export async function register(page: Page, username = uniqueUsername()): Promise<string> {
  await page.goto('/register');
  await (await formReady(page.getByLabel('Username'))).fill(username);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByLabel('Confirm password').fill(PASSWORD);
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page.getByRole('heading', { name: 'Your decks' })).toBeVisible();
  return username;
}

/** Create a deck from pasted notes; ends on the deck detail page. */
export async function createDeck(page: Page, title: string, notes: string): Promise<void> {
  await page.getByRole('link', { name: '+ New deck' }).click();
  await (await formReady(page.getByLabel('Title'))).fill(title);
  await page.getByLabel('Paste your notes').fill(notes);
  await page.getByRole('button', { name: 'Create deck & generate cards' }).click();
  await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible();
}
