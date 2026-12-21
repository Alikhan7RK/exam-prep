import { join } from 'node:path';

import { Page, expect, test } from '@playwright/test';

const OUT = join(__dirname, '..', '..', 'docs', 'screenshots');
const REVIEW_LINK = /^Review (\d+ )?due cards?$/;

async function save(page: Page, name: string, theme: string): Promise<void> {
  // No hover effects, fonts loaded and entrance animations finished before capturing.
  await page.mouse.move(0, 0);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(700);
  await page.screenshot({
    path: join(OUT, `${name}-${theme}.png`),
    fullPage: true,
    animations: 'disabled',
  });
}

async function openDeck(page: Page, title: string): Promise<void> {
  await page.getByRole('link', { name: 'Decks', exact: true }).click();
  await page.getByRole('link', { name: new RegExp(title) }).click();
  await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible();
}

// seed_demo has three decks: the light run finishes a review of "Databases" and the dark
// run one of "Python basics", so each run still has due cards to show.
const RUNS = [
  { theme: 'light', finish: 'Databases' },
  { theme: 'dark', finish: 'Python basics' },
];

// First, while every deck still has due cards.
test('capture review and the deck list on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto('/login');
  await expect(page.getByLabel('Username')).toHaveClass(/\bng-untouched\b/);
  await page.getByLabel('Username').fill('demo');
  await page.getByLabel('Password').fill('exam-prep-demo');
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.locator('.badge.due').first()).toBeVisible();
  await page.mouse.move(0, 0);
  await page.screenshot({ path: join(OUT, 'mobile-decks.png'), animations: 'disabled' });

  await openDeck(page, 'Networking basics');
  await page.getByRole('link', { name: REVIEW_LINK }).click();
  await page.getByRole('button', { name: /Show answer/ }).click();
  await page.waitForTimeout(900);
  await page.screenshot({ path: join(OUT, 'mobile-review.png'), animations: 'disabled' });
});

for (const { theme, finish } of RUNS) {
  test(`capture every page in ${theme} mode`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('exam-prep.theme', t), theme);

    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Features' })).toBeVisible();
    await save(page, 'landing', theme);

    await page.goto('/this-page-does-not-exist');
    await expect(page.getByRole('heading', { name: 'Page not found' })).toBeVisible();
    await save(page, 'not-found', theme);

    // The account created by `manage.py seed_demo`.
    await page.goto('/login');
    const username = page.getByLabel('Username');
    await expect(username).toHaveClass(/\bng-untouched\b/);
    await save(page, 'login', theme);
    await username.fill('demo');
    await page.getByLabel('Password').fill('exam-prep-demo');
    await page.getByRole('button', { name: 'Log in' }).click();
    await expect(page.getByRole('heading', { name: 'Your decks' })).toBeVisible();
    await expect(page.locator('.badge.due').first()).toBeVisible();
    await save(page, 'decks', theme);

    await openDeck(page, 'Networking basics');
    await expect(page.getByRole('link', { name: /^Review \d+ due cards?$/ })).toBeVisible();
    // Share the deck, so the page shows the share link (the dark run finds it shared already).
    const share = page.getByRole('switch', { name: 'Share' });
    if (!(await share.isChecked())) await share.click();
    const shareLink = await page.getByLabel('Share link').inputValue();
    await save(page, 'deck', theme);

    await page.getByRole('link', { name: REVIEW_LINK }).click();
    await expect(page.getByRole('heading', { level: 1, name: 'Review' })).toBeVisible();
    await page.getByRole('button', { name: /Show answer/ }).click();
    await save(page, 'review', theme);

    await openDeck(page, 'Networking basics');
    await page.getByRole('link', { name: 'Study' }).click();
    await expect(page.getByText(/^Card 1 of/)).toBeVisible();
    await save(page, 'study', theme);

    await openDeck(page, 'Networking basics');
    await page.getByRole('link', { name: 'Take quiz' }).click();
    await expect(page.getByText(/^Question 1 of/)).toBeVisible();
    await page.locator('.option').first().click();
    await save(page, 'quiz', theme);

    // Answer every due card of one deck, missing every third, to reach the summary.
    await openDeck(page, finish);
    await page.getByRole('link', { name: REVIEW_LINK }).click();
    await expect(page.getByText(/^Card 1 of/)).toBeVisible();
    for (let i = 0; !(await page.getByText('Day streak').isVisible()); i++) {
      await page.getByRole('button', { name: /Show answer/ }).click();
      await page.getByRole('button', { name: i % 3 === 2 ? /I didn't/ : /I knew it/ }).click();
      await page.waitForTimeout(250);
    }
    // Let the toast and the celebration finish first.
    await page.waitForTimeout(4000);
    await save(page, 'review-summary', theme);

    await page.getByRole('link', { name: 'Dashboard' }).click();
    await expect(page.getByRole('heading', { level: 1, name: 'Dashboard' })).toBeVisible();
    await expect(page.getByText('Loading')).toHaveCount(0);
    await save(page, 'dashboard', theme);

    await page.getByRole('link', { name: 'New deck' }).click();
    await expect(page.getByRole('heading', { level: 1, name: 'New deck' })).toBeVisible();
    await save(page, 'new-deck', theme);

    await page.getByRole('link', { name: 'Settings' }).click();
    await expect(page.getByRole('heading', { level: 1, name: 'Settings' })).toBeVisible();
    await expect(page.getByLabel('Cards per day')).not.toHaveValue('');
    await save(page, 'settings', theme);

    // The shared deck as a classmate sees it, logged out.
    await page.getByRole('button', { name: 'Log out' }).click();
    await page.goto(shareLink);
    await expect(page.getByRole('link', { name: 'Log in to copy' })).toBeVisible();
    await save(page, 'shared-deck', theme);
  });
}

// The Russian and Kazakh UI, in light mode: the deck page with its progress section, a
// card under review and the dashboard. "Networking basics" still has due cards here.
for (const language of ['ru', 'kk']) {
  test(`capture the UI in ${language}`, async ({ page }) => {
    await page.addInitScript((l) => localStorage.setItem('exam-prep.language', l), language);
    await page.addInitScript(() => localStorage.setItem('exam-prep.theme', 'light'));
    await page.goto('/login');
    const username = page.locator('input[formcontrolname=username]');
    await expect(username).toHaveClass(/\bng-untouched\b/);
    await username.fill('demo');
    await page.locator('input[formcontrolname=password]').fill('exam-prep-demo');
    await page.locator('button[type=submit]').click();
    await expect(page.locator('.badge.due').first()).toBeVisible();

    await page.locator('.deck-list a', { hasText: 'Networking basics' }).click();
    await expect(page.locator('app-deck-stats svg')).toBeVisible();
    await save(page, 'deck', language);

    await page.goto(page.url() + '/review');
    await page.locator('.mode-actions button.reveal').click();
    await page.waitForTimeout(900);
    await save(page, 'review', language);

    await page.goto('/dashboard');
    await expect(page.locator('.week-figures')).toBeVisible();
    await save(page, 'dashboard', language);
  });
}
