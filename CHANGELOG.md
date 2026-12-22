# Changelog

All notable changes to exam-prep, grouped by date. Entries are summarized from the git history.

## 2026-12-22

### Added
- `manage.py copy_database --from <url> --to <url>`: copies all app data (users with
  their password hashes, settings, decks, tags, cards, progress, stars, study history)
  between two databases, keeping ids, in one transaction. It migrates the target first,
  moves PostgreSQL's id sequences past the copied rows, and refuses a target that already
  has data unless `--force` (which replaces it). `--dry-run` prints the rows per table
  and writes nothing.
- `manage.py check_database [--url <url>]`: the database host (never the password),
  server version, migration status and rows per app table.
- "Move to Neon" in DEPLOYMENT.md: creating the Neon project in Frankfurt, which
  connection string to use (direct, not pooled) and why, the copy from PowerShell,
  switching `DATABASE_URL` on Render, and rolling back.
- SM-2 spaced repetition as an alternative to Leitner boxes, chosen per user
  (`algorithm` in `/api/auth/settings/`, Leitner by default). Cards keep an ease
  factor, interval and repetitions next to their box; undo restores them.
- `/api/cards/<id>/answer/` accepts `{"grade": 0-5}` instead of `correct`.
- Review method choice on the settings page, with a short explanation of both, and
  **Again / Hard / Good / Easy** buttons (keys 1–4) on the review page in SM-2 mode.
- Optional `language` on decks (`en`, `ru`, `kk`, `other`), kept by copies and the data
  export, with a picker on the new-deck form and the deck page.
- **Read aloud** on cards in review and study (browser speech synthesis, in the deck's
  language).
- Time spent reviewing: `POST /api/stats/time/` adds to today's study session (stored as
  `seconds`), `/api/stats/` has `minutes_today`, the review page shows a session timer
  and the dashboard the minutes studied today.
- Lighthouse CI (`.github/workflows/lighthouse.yml`, `frontend/lighthouserc.cjs`):
  performance ≥ 0.90 and accessibility ≥ 0.95 on the landing and decks pages of the
  production build, median of 3 runs, with the reports kept as an artifact.

### Changed
- `render.yaml` no longer creates a Render database: `DATABASE_URL` is set by hand
  (`sync: false`) to the Neon connection string. The old option is kept as a comment.
- `DATABASE_SSL_REQUIRE=1` keeps a stricter `sslmode` from the URL (`verify-ca`,
  `verify-full`), and Neon's pooled host (`-pooler`) turns off server-side cursors,
  which PgBouncer's transaction mode can't keep (`DATABASE_DISABLE_SERVER_SIDE_CURSORS`
  overrides it).
- Each page is loaded lazily, in its own chunk: Lighthouse performance on `/decks`
  went from 0.87 to 0.91.

## 2026-12-21

### Added
- English, Russian and Kazakh UI with `@angular/localize` runtime translations
  (`public/i18n/{en,ru,kk}.json`, extracted with `npm run i18n:extract`). The navbar's
  EN / RU / KZ switch reloads the app in the chosen language, remembered in the browser.
  Plurals use ICU messages, so Russian gets its one / few / many forms.
- `language` in `/api/auth/settings/` (`en`, `ru`, `kk`, blank until chosen). The app
  saves the switch there and applies it after login on any device.
- API error messages in Russian and Kazakh (`LocaleMiddleware`, `backend/locale/`),
  chosen by the `Accept-Language` header the app now sends with every request.
- `POST /api/decks/import/quizlet/` and **Import from Quizlet** on the new-deck page:
  paste Quizlet's export and pick its separators.
- `POST /api/decks/import/anki/` and **Import an Anki deck**: basic notes of an `.apkg`
  become cards (HTML stripped, media skipped); the deck page reports imported and
  skipped notes.
- Duplicate detection: imports and generating from notes skip a card whose question is
  already in the deck or earlier in the same import (`duplicates` in the response).
- `GET /api/decks/<id>/stats/` and a progress section on the deck page: cards per box,
  a 30-day accuracy chart and the 5 hardest cards. Per-deck answers are counted per day
  in a new `DeckStudyDay` table.
- **Practice hardest cards** (`/review/?hardest=true`): a review of the deck's 10
  most-missed cards, due or not.
- Optional `image_url` on cards (https only), shown in review, study, quiz and the
  deck page, and set in the card editor.
- Moving a card to another of your decks (PATCH `deck`) and **Move to deck** on the
  deck page.
- `POST /api/decks/<id>/cards/bulk-delete/` and a select mode on the deck page with
  **Delete selected**.
- `week` in `/api/stats/` (the last 7 days against the 7 before) and a **This week**
  tile on the dashboard; `due_tomorrow` and `due_this_week` and a **Coming up** tile.
- E2E tests for the language switch, Quizlet and Anki imports.
- `seed_demo` gives the reviewed demo decks a daily history, and `npm run screenshots`
  also captures the deck page, review and dashboard in Russian and Kazakh.

### Changed
- Cards can now be moved between your own decks (they used to stay in the deck they
  were made in).
- Test runs are steadier on a busy machine: a 15 s unit test timeout, fast password
  hashing on the throwaway E2E server, and the server-wake test timed from the first
  API call.
- The per-component style budget is 10 kB (was 8 kB) for the deck page.

### Fixed
- The navbar language switch always showed English.
- The "file is too large" message on the new-deck page was not translated.
- Three long Russian and Kazakh API messages came back doubled.

## 2026-12-20

### Added (evening)
- `POST /api/decks/<id>/share/regenerate/` gives a deck a new share link, so the old link
  stops working. The share panel has a **New link** button with a confirm step.
- `show_owner` on decks (off by default): the share page shows the owner's username only
  when it is on, set with **Show my username on the share page**.
- Personal card stars: `POST /api/cards/<id>/star/` sets or toggles a star, cards carry
  `starred`, and `GET /api/decks/<id>/review/?starred=true` reviews only starred due cards.
  Star buttons in review, study and on the deck page, and a **Review starred only** link.
- **Reverse** in study mode: the answer is shown first and you guess the question
  (`R` toggles it; remembered between visits).
- Review session size of 10, 20 or all due cards, chosen in settings and saved on the device.
- `POST /api/cards/<id>/undo/` takes back the last answer on a card (box, date, counts and
  today's study count). Review has **Undo last answer** on the card view and the summary,
  and the `U` key.
- Search box on the deck page that filters its cards by every word typed.
- Keyboard shortcut dialog, opened with `?` on any page.
- Print stylesheet: the deck page prints as a two-column cheat sheet.
- **Most due first** sort on the decks list.
- `GET /api/auth/export/`: all of a user's data (account, settings, decks, cards, stars,
  progress and study history) as a JSON download.
- `POST /api/auth/delete/` deletes the account and all its data after checking the password
  (rate-limited like password changes). Settings has a **Delete account** panel that asks
  for the password and a confirmation tick.
- Accessibility checks with `@axe-core/playwright`: an E2E test runs axe (WCAG 2.1 A and
  AA) on the landing, login, register, decks, deck, share, review, summary, study, quiz,
  dashboard and settings pages and the shortcut dialog, in the light and dark themes.

### Changed (evening)
- The share page no longer shows the owner's username unless they turn on `show_owner`.
- The deck page refreshes its due and card counts after a card is edited or deleted.
- Accessibility fixes from axe: the shortcut hint keys meet the contrast minimum, and the
  review summary's figures use only `dt`/`dd` inside their definition list.
- The end-of-review summary is its own component, so the review page's CSS fits its 4 kB
  budget; the page looks the same, pixel for pixel.

### Added
- Deck sharing. Decks have `is_public` and a random 12-character `share_slug` (the
  migration gives existing decks one). The deck page has a **Share** switch with the link
  and a copy button.
- `GET /api/shared/<slug>/`: a shared deck and its cards without logging in (`404` when
  it isn't shared), and `POST /api/shared/<slug>/copy/`: copy it, with its tags and cards
  but no review progress, into your own decks. Both are rate-limited per IP
  (`SHARED_DECK_RATE`, 60/minute).
- Public page `/share/<slug>` showing the deck read-only, with **Copy to my decks**. Logged-out
  visitors are asked to log in or register and come back to the page afterwards
  (`?returnUrl=` now works for register too, and only accepts paths inside the app).
- Fill-in-the-blank cards: a notes line like `The {{mitochondria}} is the powerhouse of the
  cell` becomes "The ____ is …" with the answer "mitochondria". Review, study, quiz, the
  deck page and the share page draw the blank, and the back of the card shows the sentence
  with the word filled in. The notes help text and example explain the format.
- Installable PWA: web app manifest, icons (including maskable ones) and the Angular
  service worker, which caches only the app's static files and never API responses. An
  **Install app** button appears in the navbar only when the browser offers installing.
- `card_count` and `due_count` on every deck in `GET /api/decks/` and
  `GET /api/decks/<id>/`. `due_count` is the number of cards due today in the user's time
  zone. Both are `Count` annotations on the decks query, and a test with
  `assertNumQueries` checks that the list takes the same number of queries for 1 deck or 60.
- Placeholder cards (skeletons) on the decks list and dashboard while their data loads,
  in place of the spinner.
- A "Waking up the server, this can take up to a minute on the free plan" note when the
  first API call has not been answered after 5 seconds. It goes away once the server
  answers.

### Changed
- The deck page reads the due count from the deck response and no longer calls
  `/api/decks/<id>/review/`.
- nginx and Vercel send the service worker files with `Cache-Control: no-cache`.
- Screenshots: the deck page with the share panel, the new deck form and the new shared
  deck page.
- The decks list reads each deck's due count from the list response and no longer sends
  one `/api/decks/<id>/review/` request per deck.
- `card_count` is counted in the decks query instead of one `COUNT` query per deck.

## 2026-12-19

### Added
- `render.yaml` Render Blueprint: the API as a free Docker web service plus a free
  PostgreSQL database, with a generated secret key, `DATABASE_URL` from the database,
  `DEBUG=0`, migrations on start and the `/api/health/` health check. The CORS and CSRF
  origins are asked for when the Blueprint is created.
- The API allows its Render host name (`RENDER_EXTERNAL_HOSTNAME`) automatically.
- `CORS_ALLOWED_ORIGIN_REGEXES` for Vercel preview deployments, and tests that the Vercel
  domain is accepted for CORS and CSRF when set in the environment.
- `python manage.py seed_demo`: the user `demo` (password `exam-prep-demo`) with three
  sample decks (networking, databases, Python basics), card progress and a study streak.
  Running it again resets that account.
- Public landing page at `/` with the features and Register / Log in buttons.
- 404 page for unknown addresses.
- exam-prep favicon (SVG, ICO, Apple touch icon), the deck's name in the deck page's title,
  a meta description and Open Graph / Twitter tags with a preview image. `SITE_URL` (or
  Vercel's production URL) makes the image URL absolute at build time.
- README screenshots taken with `npm run screenshots`.
- Vercel caches the hashed JS and CSS bundles for a year, and the frontend pins Node 24.
- Visual redesign "Ink & Highlighter", described in `docs/DESIGN.md`: Bricolage
  Grotesque and Atkinson Hyperlegible Next (self-hosted), a bottle-green and sage palette
  with a lime highlighter, light and dark tokens, a spacing, radius and shadow scale, and
  line icons in place of emoji.
- Review, study and quiz show an index card that flips in 3D, a progress bar and a fixed
  action row. Answering in review flies the card off with a green swipe or a pink shake.
  The "moved to box X" message is a toast that fades out.
- End-of-review summary with cards reviewed, percent correct, the day streak and a short
  confetti burst.
- Deck cards with colour tabs, card counts and a cards-due-today badge. The deck page leads
  with "Review N due cards" and groups export, duplicate and delete.
- Dashboard stat tiles and a month-calendar heatmap; a landing hero with an index-card mock.
- Every animation respects `prefers-reduced-motion`; the card flip becomes a cross-fade.
- Screenshots of every page in light and dark mode, plus phone shots.

### Changed
- The favicon, Apple touch icon, preview image and theme colour use the new palette.
- The dashboard heatmap runs weekdays across and weeks down, like a month calendar.
- The deck list moved from `/` to `/decks`. Logged-in users who open `/`, `/login` or
  `/register` go to `/decks`.
- DEPLOYMENT.md is now a click-by-click guide for the Render Blueprint and Vercel,
  including the variables to paste and how to run `seed_demo` once.

### Fixed
- A trailing slash in `CORS_ALLOWED_ORIGINS` or `DJANGO_CSRF_TRUSTED_ORIGINS` no longer
  stops the API from starting.
- The Docker health check uses the Render host name when it is set, instead of
  `localhost`, which the API refused.

## 2026-12-18

### Added
- Time zone per user (`timezone` on `/api/auth/settings/`, any IANA name). Registration sends
  the browser's zone, the app saves it for older users who have none, and the settings page
  shows and changes it.
- Backend settings from environment variables or `backend/.env` (documented in
  `backend/.env.example`). The app refuses to start without `DJANGO_SECRET_KEY` when
  `DJANGO_DEBUG=0`.
- PostgreSQL through `DATABASE_URL` (dj-database-url), with SQLite still the local default.
- gunicorn (`backend/gunicorn.conf.py`) and WhiteNoise for static files.
- With DEBUG off: HTTPS redirect behind a proxy, secure cookies and HSTS. HSTS preload is an
  explicit opt-in (`DJANGO_SECURE_HSTS_PRELOAD`).
- `GET /api/health/` checks the database and needs no login.
- Console logging with `DJANGO_LOG_LEVEL` and `DJANGO_LOG_FORMAT` (JSON lines by default in
  production).
- Frontend environment files; the API URL is set at build time with `API_URL`.
- Production Dockerfiles: a multi-stage backend image running gunicorn as a non-root user,
  and a frontend image on unprivileged nginx with SPA routing, gzip and security headers.
- `docker-compose.prod.yml` with PostgreSQL, the backend and the frontend
  (`.env.prod.example`).
- Vercel and Netlify configuration for the frontend, and a deployment guide (DEPLOYMENT.md).
- CI: builds both Docker images, runs `check --deploy` with production settings, and runs
  the backend tests on PostgreSQL too.

### Changed
- Study days follow the user's time zone instead of UTC: study sessions, streaks, reviewed today
  (goal progress), the activity heatmap and Leitner due dates. A review at 00:30 local time now
  counts for the new day. Users without a time zone still get UTC days.
- The backend Docker image now runs gunicorn with `DEBUG=0` by default (it used Django's
  development server). The development `docker-compose.yml` still sets `DJANGO_DEBUG=1`.
- The frontend image listens on port 8080 instead of 80.

## 2026-12-17

### Added
- Server-side deck search (`GET /api/decks/?search=`) over title, description and tags; the decks
  page uses it, so search covers decks that are not loaded yet.
- Daily study sessions recorded on every review answer, with the current and longest study
  streak, cards reviewed today and 30 days of activity in `/api/stats/`.
- Dashboard: streak tiles, a goal progress bar and a 30-day activity heatmap.
- Daily review goal per user (default 20) at `/api/auth/settings/`, and a settings page to change it.
- Change password (`POST /api/auth/password/`, rate-limited) on the settings page.
- Code quality: ruff for the backend, ESLint (angular-eslint) and Prettier for the frontend, run in a
  CI lint workflow.
- Backend coverage report in CI (fails under 95%).
- Frontend unit tests with Vitest for AuthService, the JWT interceptor, ApiService, the review page
  and the heatmap; run in CI.
- E2E tests for search, settings and streak/goal progress.

### Fixed
- The JWT interceptor now sends the token to every authenticated `/api/auth/` endpoint, not only
  `/auth/me/`.

### Changed
- Frontend code formatted with Prettier.

## 2026-12-16

### Added
- Optional hints on cards, revealed on request in study and review mode.
- Deck tags, set on create or on the deck page, with `?tag=` filtering on the decks list.
- Duplicate a deck with its tags and cards (`POST /api/decks/<id>/duplicate/`), without review progress.
- Per-deck review accuracy in `/api/stats/`, shown on the deck page.
- Paginated decks list (20 per page) with a "Load more" button.
- Friendly empty states for no decks, no cards and no cards due.
- Contributing guide, issue templates (bug report, feature request), a pull request template and this changelog.

### Changed
- Length limits: card questions 500 characters, answers 2000, hints 300, deck descriptions 1000.
  Blank deck titles are rejected; generated cards that are too long are skipped.
- `GET /api/decks/` now returns a paginated object (`count`, `next`, `previous`, `results`).

## 2026-12-15

### Added
- Playwright end-to-end tests: register and create a deck, Leitner review, card edit/delete with dashboard counts, export/import, shuffle and dark mode. They run in CI as a separate job.
- PDF uploads for card generation (pypdf), with the supported file types listed in the picker.
- Deck export as JSON or CSV (`GET /api/decks/<id>/export/`) and import from those files (`POST /api/decks/import/`), with buttons in the UI.
- Keyboard shortcuts with on-screen hints in review and study mode.
- A remembered shuffle toggle with reshuffle in study mode.
- Dark mode toggle, remembered in localStorage.
- OpenAPI schema and Swagger docs at `/api/docs/` (drf-spectacular).
- Rate limits on login, register and token refresh.
- `docker-compose.yml` to start the backend and frontend with one command.

### Fixed
- The "no cards found" hint no longer reappears when the deck page is reloaded.
- E2E tests wait for Angular forms to initialize before typing, which fixes flaky CI runs.

### Changed
- Forms use Angular reactive forms.
- Line endings are normalized to LF with `.gitattributes`.

## 2026-12-14

### Added
- JWT authentication: register, login and token refresh; decks and cards belong to their owner.
- Editing and deleting cards.
- Leitner spaced repetition (`CardProgress`) with review and answer endpoints, and a review mode in the UI.
- Stats endpoint and a dashboard page with due cards and cards per box.
- `.txt` and `.md` file uploads for card generation.
- Login and register pages, an auth guard and logout.
- Search and sort on the decks list.
- Consistent loading and error states with retry on all pages.

### Changed
- GitHub Actions updated to Node 24 based versions.

## 2026-12-13

### Added
- Django + DRF backend with `Deck` and `Card` models, admin, serializers and a REST API.
- Rule-based parser that generates flashcards from pasted notes (no AI APIs).
- Multiple-choice quiz endpoint.
- Angular frontend: decks list, create deck from notes, deck detail, study mode and quiz mode.
- Backend tests and CI for backend tests and the Angular build.
- README, `.gitignore` and MIT license.
