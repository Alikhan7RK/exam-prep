import { Page, expect, test } from '@playwright/test';

import { createDeck, formReady, register } from './helpers';

const tile = (page: Page, label: string) =>
  page.locator('.tile', { has: page.getByText(label, { exact: true }) }).locator('.value');

async function reviewCards(page: Page, answers: boolean[]): Promise<void> {
  for (const knew of answers) {
    await page.getByRole('button', { name: /Show answer/ }).click();
    const answered = page.waitForResponse((r) => r.url().includes('/answer/') && r.ok());
    await page.getByRole('button', { name: knew ? /I knew it/ : /I didn't/ }).click();
    await answered;
  }
}

test('reviewing cards updates the streak, reviewed today and goal progress', async ({ page }) => {
  await register(page);

  // Set a small goal so it can be reached in the test.
  await page.getByRole('link', { name: 'Settings' }).click();
  await formReady(page.getByLabel('Cards per day'));
  await page.getByLabel('Cards per day').fill('3');
  await page.getByRole('button', { name: 'Save goal' }).click();
  await expect(page.getByText('Saved ✓')).toBeVisible();

  await page.getByRole('link', { name: 'Dashboard' }).click();
  await expect(tile(page, 'Day streak')).toHaveText('0');
  await expect(tile(page, 'Reviewed today')).toHaveText('0');
  await expect(page.getByText("Today's goal: 0 / 3 cards")).toBeVisible();
  await expect(page.getByText('Review a card today to start a streak.')).toBeVisible();
  const goal = page.getByRole('progressbar');
  await expect(goal).toHaveAttribute('aria-valuenow', '0');

  await page.getByRole('link', { name: 'Decks', exact: true }).click();
  await createDeck(page, 'Capitals', 'France - Paris\nJapan - Tokyo\nItaly - Rome\nSpain - Madrid');
  await page.getByRole('link', { name: 'Review due cards' }).click();
  await reviewCards(page, [true, false]);

  await page.getByRole('link', { name: 'Dashboard' }).click();
  await expect(tile(page, 'Day streak')).toContainText('1');
  await expect(tile(page, 'Longest streak (days)')).toHaveText('1');
  await expect(tile(page, 'Reviewed today')).toHaveText('2');
  await expect(page.getByText("Today's goal: 2 / 3 cards")).toBeVisible();
  await expect(goal).toHaveAttribute('aria-valuenow', '2');
  await expect(page.locator('app-activity-heatmap .cell[data-level="1"]').first()).toBeVisible();

  // Reaching the goal (and going past it) caps the bar at the goal.
  await page.getByRole('link', { name: 'Decks', exact: true }).click();
  await page.getByRole('link', { name: /Capitals/ }).click();
  await page.getByRole('link', { name: 'Review due cards' }).click();
  await reviewCards(page, [true, true]);

  await page.getByRole('link', { name: 'Dashboard' }).click();
  await expect(tile(page, 'Reviewed today')).toHaveText('4');
  await expect(
    page.getByRole('region', { name: "Today's goal: 4 / 3 cards · reached 🎉" }),
  ).toBeVisible();
  await expect(goal).toHaveAttribute('aria-valuenow', '3');
  await expect(tile(page, 'Day streak')).toContainText('1');
});
