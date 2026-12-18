// `npm run build`: ng build, with the API URL taken from the API_URL environment variable.
//   API_URL=https://exam-prep-api.onrender.com/api npm run build
// Without API_URL the app calls http://localhost:8000/api (src/environments/environment.ts).
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';

const ng = createRequire(import.meta.url).resolve('@angular/cli/bin/ng.js');
const args = [ng, 'build', ...process.argv.slice(2)];
const apiUrl = process.env.API_URL?.trim();
if (apiUrl) {
  if (!/^(https?:\/\/|\/)/.test(apiUrl)) {
    console.error(`API_URL must start with http://, https:// or /, got "${apiUrl}"`);
    process.exit(1);
  }
  console.log(`Building for the API at ${apiUrl}`);
  args.push('--define', `NG_API_URL=${JSON.stringify(apiUrl)}`);
}
const result = spawnSync(process.execPath, args, { stdio: 'inherit' });
process.exit(result.status ?? 1);
