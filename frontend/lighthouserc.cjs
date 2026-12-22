// Lighthouse CI (`npx lhci autorun`): measures the landing page and the decks page of the
// production build and fails below the budgets. The decks page needs the API with the
// seed_demo data on http://localhost:8000 (see .github/workflows/lighthouse.yml).
const base = process.env.LHCI_BASE_URL ?? 'http://localhost:4200';

module.exports = {
  ci: {
    collect: {
      startServerCommand: `npx serve --single --no-clipboard --listen ${new URL(base).port} dist/frontend/browser`,
      startServerReadyPattern: 'Accepting connections',
      url: [`${base}/`, `${base}/decks`],
      numberOfRuns: 3,
      puppeteerScript: './lighthouse/login.cjs',
      // English UI (the browser language picks it), the same on every machine.
      puppeteerLaunchOptions: { args: ['--no-sandbox', '--lang=en-US'] },
      settings: {
        chromeFlags: '--no-sandbox --lang=en-US',
        // Keep the login from the puppeteer script.
        disableStorageReset: true,
      },
    },
    assert: {
      // Judge the median of the runs, not the best one.
      aggregationMethod: 'median-run',
      assertions: {
        'categories:performance': ['error', { minScore: 0.9 }],
        'categories:accessibility': ['error', { minScore: 0.95 }],
      },
    },
    upload: {
      target: 'filesystem',
      outputDir: './lighthouse/reports',
    },
  },
};
