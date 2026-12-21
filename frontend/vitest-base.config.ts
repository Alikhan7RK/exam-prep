import { defineConfig } from 'vitest/config';

// Loaded by `ng test` (angular.json: test.options.runnerConfig); the Angular builder adds
// the rest of the setup.
export default defineConfig({
  test: {
    // The first test in each file also pays for setting up its Angular test environment,
    // which can pass the default 5 s when every core of a slow machine is busy.
    testTimeout: 15_000,
  },
});
