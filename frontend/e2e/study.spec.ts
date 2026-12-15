import { Page, expect, test } from '@playwright/test';

import { createDeck, register } from './helpers';

const TERMS = ['A1', 'B2', 'C3', 'D4', 'E5', 'F6', 'G7', 'H8'];

/** Read every question in the order study mode shows them. */
async function readOrder(page: Page): Promise<string[]> {
  const seen: string[] = [];
  for (let i = 0; i < TERMS.length; i++) {
    await expect(page.getByText(`Card ${i + 1} of ${TERMS.length}`)).toBeVisible();
    seen.push((await page.locator('.flashcard .text').textContent())!.trim());
    await page.keyboard.press('ArrowRight');
  }
  return seen;
}

test('shuffle option in study mode is remembered and can be turned off', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Shuffle', TERMS.map((t) => `${t} - answer ${t}`).join('\n'));
  await page.getByRole('link', { name: 'Study' }).click();

  const shuffle = page.getByRole('checkbox', { name: 'Shuffle' });
  // Shown only while shuffling; it re-renders together with the new card order,
  // so waiting for it avoids reading the old order ("Card 1 of 8" never changes).
  const reshuffle = page.getByRole('button', { name: 'Reshuffle' });
  await expect(shuffle).not.toBeChecked();
  expect(await readOrder(page)).toEqual(TERMS);

  await shuffle.check();
  await expect(reshuffle).toBeVisible();
  const shuffled = await readOrder(page);
  expect([...shuffled].sort()).toEqual(TERMS);
  expect(shuffled).not.toEqual(TERMS); // 1 in 40,320 chance of a false failure

  // The choice survives a reload; turning it off restores the deck order.
  await page.reload();
  await expect(shuffle).toBeChecked();
  await shuffle.uncheck();
  await expect(reshuffle).toBeHidden();
  expect(await readOrder(page)).toEqual(TERMS);

  // "S" toggles it from the keyboard.
  await page.locator('body').click({ position: { x: 5, y: 5 } });
  await page.keyboard.press('s');
  await expect(shuffle).toBeChecked();
  await expect(reshuffle).toBeVisible();
});
