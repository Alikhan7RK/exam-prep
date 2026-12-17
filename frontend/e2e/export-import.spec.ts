import { readFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';

import { createDeck, register } from './helpers';

test('export a deck as JSON and CSV, then import it again', async ({ page }) => {
  await register(page);
  await createDeck(page, 'Export Me', 'Alpha - first letter\nOmega: last letter');

  // JSON export downloads a file with both cards.
  const [jsonDownload] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Export JSON' }).click(),
  ]);
  expect(jsonDownload.suggestedFilename()).toBe('export-me.json');
  const jsonPath = await jsonDownload.path();
  const exported = JSON.parse(readFileSync(jsonPath, 'utf-8'));
  expect(exported.title).toBe('Export Me');
  expect(exported.cards).toEqual([
    { question: 'Alpha', answer: 'first letter' },
    { question: 'Omega', answer: 'last letter' },
  ]);

  const [csvDownload] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Export CSV' }).click(),
  ]);
  expect(csvDownload.suggestedFilename()).toBe('export-me.csv');
  expect(readFileSync(await csvDownload.path(), 'utf-8')).toContain('Omega,last letter');

  // Importing the JSON file creates a copy of the deck and opens it.
  await page.getByRole('link', { name: 'Decks', exact: true }).click();
  await page
    .getByLabel('Import a deck from a JSON or CSV file')
    .setInputFiles({
      name: 'export-me.json',
      mimeType: 'application/json',
      buffer: readFileSync(jsonPath),
    });
  await expect(page.getByRole('heading', { level: 1, name: 'Export Me' })).toBeVisible();
  await expect(page.getByRole('heading', { name: '2 cards' })).toBeVisible();
  await expect(page.locator('ol.cards > li').nth(1)).toContainText('Omega');

  // Both decks are listed now; a bad file shows an error.
  await page.getByRole('link', { name: 'Decks', exact: true }).click();
  await expect(page.getByRole('link', { name: /Export Me/ })).toHaveCount(2);
  await page
    .getByLabel('Import a deck from a JSON or CSV file')
    .setInputFiles({
      name: 'bad.csv',
      mimeType: 'text/csv',
      buffer: Buffer.from('front,back\nq,a\n'),
    });
  await expect(page.getByRole('alert')).toContainText('"question" and "answer" columns');
});
