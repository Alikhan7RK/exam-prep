import { existsSync } from 'node:fs';
import { join } from 'node:path';

import { defineConfig, devices } from '@playwright/test';

export const backendDir = join(__dirname, '..', 'backend');

/** Python from the backend virtualenv if there is one, else from PATH (CI). */
export function python(): string {
  if (process.env['E2E_PYTHON']) return process.env['E2E_PYTHON'];
  const venv =
    process.platform === 'win32'
      ? join(backendDir, '.venv', 'Scripts', 'python.exe')
      : join(backendDir, '.venv', 'bin', 'python');
  return existsSync(venv) ? `"${venv}"` : 'python';
}

const py = python();
const isCI = !!process.env['CI'];

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  forbidOnly: isCI,
  retries: isCI ? 1 : 0,
  reporter: isCI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: 'http://localhost:4200',
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      // A fresh throwaway database for every run.
      command: `${py} manage.py migrate --no-input && ${py} manage.py flush --no-input && ${py} manage.py runserver 8000 --noreload`,
      cwd: backendDir,
      url: 'http://localhost:8000/admin/login/',
      // Many users register within a minute, so auth throttling is off here.
      env: {
        DJANGO_DB_NAME: join(backendDir, 'e2e.sqlite3'),
        DJANGO_DEBUG: '1',
        DJANGO_AUTH_THROTTLE: '0',
        // Test accounts only: fast hashing keeps register and login well inside the timeouts.
        DJANGO_FAST_PASSWORD_HASHER: '1',
      },
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: 'npm start -- --port 4200',
      url: 'http://localhost:4200',
      reuseExistingServer: !isCI,
      timeout: 180_000,
    },
  ],
});
