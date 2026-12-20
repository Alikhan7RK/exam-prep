import AxeBuilder from '@axe-core/playwright';
import { Page, expect, test } from '@playwright/test';

import { createDeck, register } from './helpers';

const NOTES = `Osmosis - movement of water across a membrane
The {{mitochondria}} is the powerhouse of the cell
Q: What does DNA stand for?
A: Deoxyribonucleic acid`;

/** Run axe on the page (WCAG 2.1 A and AA) and fail with a readable list of violations. */
async function expectNoViolations(page: Page, name: string): Promise<void> {
  // Let entry animations finish so colours are measured at rest.
  await page.waitForTimeout(700);
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  const report = results.violations.map(
    (v) =>
      `${v.id} (${v.impact}): ${v.help}\n    ${v.nodes.map((n) => n.target.join(' ')).join('\n    ')}`,
  );
  expect(report, `${name} has accessibility violations`).toEqual([]);
}

for (const theme of ['light', 'dark']) {
  test(`main pages pass axe checks in the ${theme} theme`, async ({ page }) => {
    test.setTimeout(90_000);
    await page.addInitScript((t) => localStorage.setItem('exam-prep.theme', t), theme);
    await page.emulateMedia({ reducedMotion: 'reduce' });

    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await expectNoViolations(page, 'landing');
    await page.goto('/login');
    await expect(page.getByRole('button', { name: 'Log in' })).toBeVisible();
    await expectNoViolations(page, 'login');
    await page.goto('/register');
    await expect(page.getByRole('button', { name: 'Create account' })).toBeVisible();
    await expectNoViolations(page, 'register');

    await register(page);
    await expectNoViolations(page, 'empty decks list');
    await createDeck(page, 'Cell biology', NOTES);
    await expectNoViolations(page, 'deck page');
    const toggle = page.getByRole('switch', { name: 'Share' });
    await toggle.click();
    await expect(toggle).toBeChecked();
    await page.getByRole('button', { name: 'Star card' }).first().click();
    await expectNoViolations(page, 'deck page, shared');
    const link = await page.getByLabel('Share link').inputValue();

    await page.getByRole('link', { name: 'All decks' }).click();
    await expect(page.getByText('Cell biology')).toBeVisible();
    await expectNoViolations(page, 'decks list');

    await page.goto(new URL(link).pathname.replace('/share/', '/share/'));
    await expect(page.getByRole('heading', { level: 1, name: 'Cell biology' })).toBeVisible();
    await expectNoViolations(page, 'share page');

    await page.getByRole('link', { name: 'Decks' }).click();
    await page.getByText('Cell biology').click();
    await page.getByRole('link', { name: /^Review \d+ due/ }).click();
    await expect(page.getByText(/Card 1 of/)).toBeVisible();
    await expectNoViolations(page, 'review');
    await page.getByRole('button', { name: /Show answer/ }).click();
    await expectNoViolations(page, 'review, answer shown');
    for (let i = 0; i < 3; i++) {
      await page.getByRole('button', { name: /I knew it/ }).click();
      if (i < 2) await page.getByRole('button', { name: /Show answer/ }).click();
    }
    await expect(page.getByText('Day streak')).toBeVisible();
    await expectNoViolations(page, 'review summary');

    await page.getByRole('link', { name: 'Back to deck' }).first().click();
    await page.getByRole('link', { name: 'Study', exact: true }).click();
    await expect(page.getByText(/Card 1 of/)).toBeVisible();
    await expectNoViolations(page, 'study');

    await page.getByRole('link', { name: 'Back to deck' }).first().click();
    await page.getByRole('link', { name: 'Take quiz' }).click();
    await expect(page.getByText(/Question 1 of/)).toBeVisible();
    await expectNoViolations(page, 'quiz');

    await page.getByRole('link', { name: 'Dashboard' }).click();
    await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
    await expectNoViolations(page, 'dashboard');

    await page.getByRole('link', { name: 'Settings' }).click();
    await expect(page.getByRole('heading', { name: 'Settings' })).toBeVisible();
    await expectNoViolations(page, 'settings');

    await page.keyboard.press('?');
    await expect(page.getByRole('dialog', { name: 'Keyboard shortcuts' })).toBeVisible();
    await expectNoViolations(page, 'shortcut dialog');
  });
}
