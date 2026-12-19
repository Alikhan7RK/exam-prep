import { Page, expect, test } from '@playwright/test';

import { createDeck, register } from './helpers';

/**
 * yyyy-mm-dd of the user's "today" plus `days`. The app saves the browser's time
 * zone for new users, so the backend counts days in this machine's local time.
 */
function isoDatePlus(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() + days);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

/** How Angular's `mediumDate` pipe (en-US) shows a yyyy-mm-dd date. */
function mediumDate(iso: string): string {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(y, m - 1, d).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

async function answer(page: Page, button: RegExp) {
  const response = page.waitForResponse(
    (r) => r.url().includes('/answer/') && r.request().method() === 'POST',
  );
  await page.getByRole('button', { name: button }).click();
  return (await response).json() as Promise<{ box: number; next_review: string }>;
}

test('review due cards with "I knew it" and "I didn\'t"', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Capitals', 'France - Paris\nJapan - Tokyo');
  const accuracy = page.getByLabel('Review accuracy');
  await expect(accuracy).toContainText('No review answers yet');

  await page.getByRole('link', { name: 'Review due cards' }).click();
  await expect(page.getByRole('heading', { name: 'Review' })).toBeVisible();

  // First card: reveal, then "I knew it" -> box 2, due in 2 days.
  await expect(page.getByText('Card 1 of 2')).toBeVisible();
  await expect(page.getByText('New card')).toBeVisible();
  await expect(page.getByText('France')).toBeVisible();
  await expect(page.getByText('Paris')).toBeHidden();
  await expect(page.getByRole('button', { name: /I knew it/ })).toBeHidden();

  await page.getByRole('button', { name: 'Show answer' }).click();
  await expect(page.getByText('Paris')).toBeVisible();

  const knew = await answer(page, /I knew it/);
  expect(knew).toMatchObject({ box: 2, next_review: isoDatePlus(2) });
  await expect(
    page.getByText(`Last card → box 2, next review ${mediumDate(knew.next_review)}`),
  ).toBeVisible();

  // Second card: "I didn't" -> box 1, due tomorrow.
  await expect(page.getByText('Card 2 of 2')).toBeVisible();
  await page.getByRole('button', { name: 'Show answer' }).click();
  await expect(page.getByText('Tokyo')).toBeVisible();
  const missed = await answer(page, /I didn't/);
  expect(missed).toMatchObject({ box: 1, next_review: isoDatePlus(1) });

  // Summary, and nothing is due any more.
  await expect(page.getByText('1 / 2')).toBeVisible();
  await expect(page.getByText('You knew 1 and missed 1.')).toBeVisible();
  await page.getByRole('button', { name: 'Check for more' }).click();
  await expect(page.getByText('No cards are due today.')).toBeVisible();

  // The deck page now shows the review accuracy.
  await page
    .getByRole('link', { name: /Back to deck/ })
    .first()
    .click();
  await expect(accuracy).toContainText('50% accuracy');
  await expect(accuracy).toContainText('1 known, 1 missed');
});

test('keyboard shortcuts in review and study mode', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Keys', 'One - 1\nTwo - 2\nThree - 3');

  // Review: Space shows the answer, 2 = knew it, 1 = didn't.
  await page.getByRole('link', { name: 'Review due cards' }).click();
  await expect(page.getByLabel('Keyboard shortcuts')).toContainText('I knew it');
  await expect(page.getByText('Card 1 of 3')).toBeVisible();
  await page.keyboard.press('2'); // ignored until the answer is shown
  await expect(page.getByText('Card 1 of 3')).toBeVisible();
  await page.keyboard.press('Space');
  await expect(page.getByRole('button', { name: /I knew it/ })).toBeVisible();
  await page.keyboard.press('2');
  await expect(page.getByText('Last card → box 2')).toBeVisible();
  await expect(page.getByText('Card 2 of 3')).toBeVisible();
  await page.keyboard.press('Space');
  await page.keyboard.press('1');
  await expect(page.getByText('Last card → box 1')).toBeVisible();

  // Study: Space flips, arrows move.
  await page.goto(page.url().replace('/review', '/study'));
  await expect(page.getByText('Card 1 of 3')).toBeVisible();
  await page.keyboard.press('Space');
  await expect(page.getByText('Answer', { exact: true })).toBeVisible();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByText('Card 2 of 3')).toBeVisible();
  await expect(page.getByText('Question', { exact: true })).toBeVisible();
  await page.keyboard.press('ArrowLeft');
  await expect(page.getByText('Card 1 of 3')).toBeVisible();
});
