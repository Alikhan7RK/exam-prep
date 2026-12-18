// Production settings (ng build). `ng serve` and the tests use environment.development.ts.

/** Replaced at build time when NG_API_URL is defined, see apiUrl below. */
declare const NG_API_URL: string | undefined;

export const environment = {
  production: true,
  /**
   * Base URL of the backend API, without a trailing slash. Set it at build time with the
   * API_URL environment variable: API_URL=https://api.example.com/api npm run build
   * (scripts/build.mjs passes it on as NG_API_URL). The Docker image takes it as a build arg.
   */
  apiUrl: (typeof NG_API_URL === 'string' && NG_API_URL
    ? NG_API_URL
    : 'http://localhost:8000/api'
  ).replace(/\/+$/, ''),
};
