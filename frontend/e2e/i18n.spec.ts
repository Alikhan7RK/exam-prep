import { Page, expect, test } from '@playwright/test';

import { createDeck, register } from './helpers';

const NOTES = 'Osmosis - water moving across a membrane\nMitosis - cell division';

/** Pick a language in the navbar; the page reloads in it. */
async function switchTo(page: Page, code: 'en' | 'ru' | 'kk'): Promise<void> {
  await Promise.all([
    page.waitForEvent('load'),
    page.locator('.language select').selectOption(code),
  ]);
  await expect(page.locator('html')).toHaveAttribute('lang', code);
}

test('the UI switches to Russian and Kazakh, and the account keeps the choice', async ({
  page,
}) => {
  await register(page);
  await createDeck(page, 'Biology', NOTES);
  const deckUrl = page.url();

  // Russian: navbar, deck page and the review flow.
  await switchTo(page, 'ru');
  const nav = page.getByRole('navigation');
  await expect(nav.getByRole('link', { name: 'Колоды' })).toBeVisible();
  await expect(nav.getByRole('link', { name: 'Статистика' })).toBeVisible();
  await expect(nav.getByRole('button', { name: 'Выйти' })).toBeVisible();
  await expect(page.getByRole('heading', { name: '2 карточки' })).toBeVisible();

  await page.getByRole('link', { name: 'Повторить 2 карточки' }).click();
  await expect(page.getByRole('heading', { name: 'Повторение' })).toBeVisible();
  await expect(page.getByText('Карточка 1 из 2')).toBeVisible();
  await page.getByRole('button', { name: /Показать ответ/ }).click();
  await expect(page.getByRole('button', { name: /Не знал/ })).toBeVisible();
  await page.getByRole('button', { name: /^Знал/ }).click();
  await expect(page.getByText('Карточка 2 из 2')).toBeVisible();

  // Kazakh, chosen on the review page.
  await switchTo(page, 'kk');
  await expect(nav.getByRole('link', { name: 'Колодалар' })).toBeVisible();
  await expect(nav.getByRole('link', { name: 'Баптаулар' })).toBeVisible();
  await expect(nav.getByRole('button', { name: 'Шығу' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Қайталау' })).toBeVisible();
  await page.getByRole('button', { name: /Жауапты көрсету/ }).click();
  await expect(page.getByRole('button', { name: /Білмедім/ })).toBeVisible();
  await expect(page.getByRole('button', { name: /^Білдім/ })).toBeVisible();

  // The account remembers Kazakh: a device that forgot the choice switches back to it.
  await page.evaluate(() => localStorage.removeItem('exam-prep.language'));
  await page.goto(deckUrl);
  await expect(page.locator('html')).toHaveAttribute('lang', 'kk');
  await expect(nav.getByRole('link', { name: 'Колодалар' })).toBeVisible();

  // And back to English.
  await switchTo(page, 'en');
  await expect(nav.getByRole('link', { name: 'Decks' })).toBeVisible();
  await expect(page.getByRole('heading', { name: '2 cards' })).toBeVisible();
});

test('API messages come back in the UI language', async ({ page }) => {
  await register(page);
  await switchTo(page, 'ru');
  await page.goto('/settings');
  const field = page.locator('input[formcontrolname=current]');
  await field.fill('not-my-password');
  await page.locator('input[formcontrolname=next]').fill('Another-Strong-Pass-7');
  await page.locator('input[formcontrolname=confirm]').fill('Another-Strong-Pass-7');
  await page.getByRole('button', { name: 'Сменить пароль' }).click();
  await expect(page.getByRole('alert')).toContainText('Текущий пароль указан неверно.');
});
