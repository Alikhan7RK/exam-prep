import { expect, test } from '@playwright/test';

import { register } from './helpers';

const NOTICE = 'Waking up the server, this can take up to a minute on the free plan.';

test('a slow first API call shows the waking-up note until the server answers', async ({
  page,
}) => {
  await register(page);

  // Hold every API call until 8 seconds after the first one, like a server starting up.
  // The clock starts at the first call, not at page load, so a slow page load on a busy
  // machine does not use up the wait before the app has asked anything.
  let wakeAt: number | undefined;
  await page.route('http://localhost:8000/api/**', async (route) => {
    wakeAt ??= Date.now() + 8_000;
    const wait = wakeAt - Date.now();
    if (wait > 0) await new Promise((resolve) => setTimeout(resolve, wait));
    await route.continue();
  });
  await page.goto('/decks');

  const notice = page.getByRole('status').filter({ hasText: NOTICE });
  await expect(notice).toBeHidden();
  await expect(notice).toBeVisible({ timeout: 15_000 });
  await expect(notice).toBeHidden({ timeout: 10_000 });
  await expect(page.getByText('No decks yet')).toBeVisible();
});

test('a quick first API call never shows the note', async ({ page }) => {
  await register(page);
  await page.goto('/decks');
  await expect(page.getByText('No decks yet')).toBeVisible();
  await page.waitForTimeout(5_500);
  await expect(page.getByText(NOTICE)).toHaveCount(0);
});
