// `npm run build`: ng build, with the API URL taken from the API_URL environment variable.
//   API_URL=https://exam-prep-api.onrender.com/api npm run build
// Without API_URL the app calls http://localhost:8000/api (src/environments/environment.ts).
//
// SITE_URL (e.g. https://exam-prep.vercel.app) makes the Open Graph image URL absolute,
// as link previews require; on Vercel the production URL is used when SITE_URL is unset.
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const ng = createRequire(import.meta.url).resolve('@angular/cli/bin/ng.js');
const args = [ng, 'build', ...process.argv.slice(2)];
const apiUrl = process.env.API_URL?.trim();
const vercelHost = process.env.VERCEL_PROJECT_PRODUCTION_URL?.trim();
const siteUrl = (
  process.env.SITE_URL?.trim() || (vercelHost ? `https://${vercelHost}` : '')
).replace(/\/+$/, '');
if (siteUrl && !/^https?:\/\/[^/]+/.test(siteUrl)) {
  console.error(`SITE_URL must start with http:// or https://, got "${siteUrl}"`);
  process.exit(1);
}
if (apiUrl) {
  if (!/^(https?:\/\/|\/)/.test(apiUrl)) {
    console.error(`API_URL must start with http://, https:// or /, got "${apiUrl}"`);
    process.exit(1);
  }
  console.log(`Building for the API at ${apiUrl}`);
  args.push('--define', `NG_API_URL=${JSON.stringify(apiUrl)}`);
}
const result = spawnSync(process.execPath, args, { stdio: 'inherit' });
if (result.status === 0 && siteUrl) {
  absoluteSocialUrls('dist/frontend/browser/index.html', siteUrl);
}
process.exit(result.status ?? 1);

/** Point og:image at the full URL and add og:url, so link previews find them. */
function absoluteSocialUrls(indexPath, site) {
  if (!existsSync(indexPath)) return;
  const html = readFileSync(indexPath, 'utf8')
    .replace('content="/og-image.png"', `content="${site}/og-image.png"`)
    .replace(
      '<meta property="og:type"',
      `<meta property="og:url" content="${site}/">\n    <meta property="og:type"`,
    );
  writeFileSync(indexPath, html);
  console.log(`Open Graph URLs point at ${site}`);
}
