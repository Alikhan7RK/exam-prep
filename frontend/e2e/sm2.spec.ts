import { Page, expect, test } from '@playwright/test';

import { createDeck, register, REVIEW_LINK } from './helpers';

interface Progress {
  box: number;
  next_review: string;
  ease_factor: number;
  interval: number;
  repetitions: number;
}

/** yyyy-mm-dd of the user's "today" plus `days` (new users get this machine's time zone). */
function isoDatePlus(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() + days);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function nextAnswer(page: Page): Promise<{ body: unknown; progress: Promise<Progress> }> {
  return page
    .waitForResponse((r) => r.url().includes('/answer/') && r.request().method() === 'POST')
    .then((r) => ({ body: r.request().postDataJSON(), progress: r.json() }));
}

test('SM-2: choose it in settings, then grade cards with Again / Hard / Good / Easy', async ({
  page,
}) => {
  await register(page);
  await page.getByRole('link', { name: 'Settings' }).click();
  const leitner = page.getByRole('radio', { name: /Leitner boxes/ });
  const sm2 = page.getByRole('radio', { name: /SM-2/ });
  await expect(leitner).toBeChecked();
  await sm2.check();
  await expect(page.getByText('Saved ✓')).toBeVisible();

  // It is saved on the account: a reload still shows SM-2.
  await page.reload();
  await expect(page.getByRole('radio', { name: /SM-2/ })).toBeChecked();

  await page.getByRole('link', { name: 'Decks', exact: true }).click();
  await createDeck(page, 'Capitals', 'France - Paris\nJapan - Tokyo');
  await page.getByRole('link', { name: REVIEW_LINK }).click();
  await expect(page.getByText('Card 1 of 2')).toBeVisible();
  await page.getByRole('button', { name: 'Show answer' }).click();

  const grades = page.getByRole('group', { name: 'How well did you know it?' });
  await expect(grades.getByRole('button')).toHaveText([
    /Again\s*1/,
    /Hard\s*2/,
    /Good\s*3/,
    /Easy\s*4/,
  ]);
  await expect(page.getByRole('button', { name: /I knew it/ })).toHaveCount(0);

  // Good (grade 4): first interval, 1 day; the ease stays 2.5.
  let answer = nextAnswer(page);
  await grades.getByRole('button', { name: /Good/ }).click();
  let { body, progress } = await answer;
  expect(body).toEqual({ grade: 4 });
  expect(await progress).toMatchObject({
    interval: 1,
    repetitions: 1,
    ease_factor: 2.5,
    next_review: isoDatePlus(1),
  });
  await expect(page.getByText(/^Next review /)).toBeVisible();

  // Easy with the keyboard (4 = grade 5): the ease goes up to 2.6.
  await expect(page.getByText('Card 2 of 2')).toBeVisible();
  await page.keyboard.press('Space');
  answer = nextAnswer(page);
  await page.keyboard.press('4');
  ({ body, progress } = await answer);
  expect(body).toEqual({ grade: 5 });
  expect(await progress).toMatchObject({ interval: 1, repetitions: 1, ease_factor: 2.6 });

  await expect(page.getByText('Day streak')).toBeVisible();
});
