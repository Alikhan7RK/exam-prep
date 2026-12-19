// `npm run screenshots`: start the app with the seed_demo data and save screenshots of
// every page in light and dark mode to docs/screenshots (used in the README).
import { join } from 'node:path';

import { defineConfig, devices } from '@playwright/test';

import { backendDir, python } from './playwright.config';

const py = python();

export default defineConfig({
  testDir: './screenshots',
  workers: 1,
  reporter: 'list',
  use: { baseURL: 'http://localhost:4200' },
  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        viewport: { width: 1200, height: 800 },
        colorScheme: 'light',
        // seed_demo dates the study history in UTC, so the browser uses UTC as well.
        timezoneId: 'UTC',
      },
    },
  ],
  webServer: [
    {
      command: [
        `${py} manage.py migrate --no-input`,
        `${py} manage.py flush --no-input`,
        `${py} manage.py seed_demo`,
        `${py} manage.py runserver 8000 --noreload`,
      ].join(' && '),
      cwd: backendDir,
      url: 'http://localhost:8000/api/health/',
      env: {
        DJANGO_DB_NAME: join(backendDir, 'screenshots.sqlite3'),
        DJANGO_DEBUG: '1',
      },
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: 'npm start -- --port 4200',
      url: 'http://localhost:4200',
      reuseExistingServer: true,
      timeout: 180_000,
    },
  ],
});
