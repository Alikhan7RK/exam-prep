# exam-prep

[![Backend tests](https://github.com/Alikhan7RK/exam-prep/actions/workflows/backend.yml/badge.svg)](https://github.com/Alikhan7RK/exam-prep/actions/workflows/backend.yml)
[![Frontend build](https://github.com/Alikhan7RK/exam-prep/actions/workflows/frontend.yml/badge.svg)](https://github.com/Alikhan7RK/exam-prep/actions/workflows/frontend.yml)
![Backend coverage](https://img.shields.io/badge/backend%20coverage-98%25-brightgreen)

Paste your lecture notes, get flashcards and a quiz.

**exam-prep** turns plain-text lecture notes into a deck of flashcards using a
simple rule-based parser (no AI APIs, no keys). You can then study the cards,
review them with Leitner spaced repetition and test yourself with
multiple-choice quizzes.

## Screenshots

| Landing page | Your decks |
| --- | --- |
| ![The landing page with a large headline and an index-card mock flipping to its answer](docs/screenshots/landing-light.png) | ![Deck cards with colour tabs, card counts and cards-due-today badges](docs/screenshots/decks-light.png) |
| **Deck page** | **Review** |
| ![A deck page led by a large Review 4 due cards button, with accuracy beside it and the export, duplicate and delete actions grouped below](docs/screenshots/deck-light.png) | ![Reviewing a card: the progress bar, the flipped index card with the answer and the I didn't / I knew it buttons](docs/screenshots/review-light.png) |
| **End of a review** | **Dashboard** |
| ![The review summary with cards reviewed, percent correct and the day streak](docs/screenshots/review-summary-light.png) | ![The dashboard with stat tiles, the daily goal, the streak, a month-calendar heatmap and cards per Leitner box](docs/screenshots/dashboard-light.png) |
| **Shared deck (logged out)** | **New deck** |
| ![A shared deck as a classmate sees it: the cards read-only and a Log in to copy button](docs/screenshots/shared-deck-light.png) | ![The new deck form with the line formats, including fill-in-the-blank, explained under the notes](docs/screenshots/new-deck-light.png) |
| **Dark mode: review** | **Dark mode: dashboard** |
| ![Reviewing a card in dark mode](docs/screenshots/review-dark.png) | ![The dashboard in dark mode](docs/screenshots/dashboard-dark.png) |
| ![The deck page in Russian, with its progress section: cards per box, the 30-day accuracy chart and the hardest cards](docs/screenshots/deck-ru.png) | ![The dashboard in Kazakh, with the weekly summary and the cards coming up](docs/screenshots/dashboard-kk.png) |
| ![Reviewing a card in Russian](docs/screenshots/review-ru.png) | ![Reviewing a card in Kazakh](docs/screenshots/review-kk.png) |

<p>
  <img src="docs/screenshots/mobile-decks.png" width="240" alt="The deck list on a 375px wide phone screen">
  <img src="docs/screenshots/mobile-review.png" width="240" alt="Reviewing a card on a phone, with the answer buttons at the bottom of the screen">
</p>

Every page is captured in light and dark mode in [`docs/screenshots/`](docs/screenshots/)
(study, quiz, settings, login and the 404 page as well). The visual
direction, fonts, colours and motion are described in [`docs/DESIGN.md`](docs/DESIGN.md).

The screenshots show the `seed_demo` sample data. To retake them, run
`npm run screenshots` in `frontend/`. It starts both servers on a fresh database,
seeds the demo account and saves every page in light and dark mode, plus two phone
shots, to `docs/screenshots/`.

## Features

- **English, Russian and Kazakh**: the navbar's language switch (EN / RU / KZ) changes
  the whole UI. The choice is saved in the browser and on your account, so it follows you
  to other devices after login. The app sends the language with every API request
  (`Accept-Language`), and API error messages come back in Russian or Kazakh too.
- **Landing page** at `/` for visitors, with what the app does and Register / Log in
  buttons. Logged-in users go straight to their decks at `/decks`. Unknown addresses
  show a 404 page.
- **Accounts**: register and log in with JWT. Each user only sees their own decks.
  Login, register, token refresh and password changes are rate-limited per IP.
- **Settings page**: change your daily review goal, review session size, review method
  (Leitner boxes or SM-2), time zone and password, or delete your account (it asks for your password and a confirmation tick;
  everything is deleted). `GET /api/auth/export/` downloads all your data as JSON first
- **Decks**: create, list, search, sort, duplicate and delete decks of flashcards.
  The list loads 20 decks at a time with a "Load more" button. Search runs on the
  server, so it finds any deck by its title, description or tags, loaded or not.
  Each deck shows its card count and how many cards are due today, both taken from
  the list response. Sort by newest, title, most cards or **most due first**.
- **Share decks with classmates**: turn on **Share** on the deck page and copy the
  link (`/share/<random code>`). Anyone with it sees the deck and its cards
  read-only, without an account. **Copy to my decks** asks visitors to log in (or
  register) and brings them back; the copy is a private deck of their own, without
  anyone's review progress. Turning sharing off makes the link stop working, and
  **New link** (after a confirm step) replaces the link so the old one stops working
  for good. The share page shows your username only if you tick **Show my username
  on the share page**; it's off by default.
- **Import from Quizlet**: on the new-deck page, choose **Import from Quizlet**, paste the
  text Quizlet exports and pick its separators (Tab, comma or your own between term and
  definition; new line, semicolon or your own between cards). The form counts the cards
  as you type.
- **Import Anki decks**: upload an Anki `.apkg` package (up to 20 MB). The front and back
  of each basic note become a card; HTML formatting is removed and pictures and sounds are
  left out. The deck page then says how many cards were imported and how many notes were
  skipped (cloze and other note types, empty or too long sides).
- **No duplicate cards**: imports and generating cards from notes skip a card whose
  question (ignoring case and spacing) is already in the deck or earlier in the import.
- **Tags**: tag decks (e.g. `biology, midterm`) when creating them or on the deck
  page, and click a tag to list only the decks with that tag
- **Generate from notes**: paste notes, or upload a file, and get one card per line:
  - Supported files: `.txt` and `.md` (UTF-8, max 1 MB) and text-based `.pdf`
    (max 10 MB, 200 pages; scanned PDFs have no text to read)
  - `Term - definition` (also `–` and `—`)
  - `Term: definition`
  - `Q: question` followed by `A: answer`
  - Fill in the blank: `The {{mitochondria}} is the powerhouse of the cell` becomes
    the question "The ____ is the powerhouse of the cell" with the answer
    "mitochondria". Several blanks on a line make one card whose answers are joined
    by ", ". Review, study and quiz draw the blank as a highlighted line, and the
    back of the card shows the sentence with the hidden word filled in.
  - List markers (`-`, `*`, `•`, `1.`) and Markdown bold (`**`, `__`) are stripped;
    other lines are ignored
- **Edit cards**: fix or delete any card on the deck page. A question can be up to
  500 characters and an answer up to 2000; empty values are rejected. The due and
  card counts update after each change, and a search box filters the cards by every
  word you type (question, answer or hint).
- **Card pictures**: a card can have an image address (`https://` only), set when editing
  it. The picture shows above the question in review, study and quiz, and as a thumbnail
  on the deck page; a link that does not load is simply hidden.
- **Move and bulk delete**: **Move to deck** on a card moves it (with your progress) to
  another of your decks. **Select** on the deck page adds a checkbox to each card and a
  **Delete selected** bar.
- **Stars**: star any card in review, study or on the deck page (stars are personal).
  When a deck has starred cards, **Review starred only** reviews just the starred
  cards that are due.
- **Print**: printing the deck page gives a two-column cheat sheet of every card,
  black on white, without buttons or panels.
- **Hints**: cards can have an optional hint (up to 300 characters, set when editing
  a card), shown on request in study and review mode
- **Export and import**: download a deck as JSON or CSV, and import such a file as
  a new deck. CSV cells that start with `=`, `+`, `-` or `@` get a `'` prefix so
  spreadsheets don't run them as formulas. Import removes the prefix again.
- **Review mode**: see the cards due today, reveal the answer and press "I knew it" or
  "I didn't" (Leitner boxes), or rate it **Again / Hard / Good / Easy** (SM-2, chosen
  in settings). **Undo last answer** takes the last answer back (the card returns to
  the box, date and SM-2 state it had). A session takes 10, 20 or all due cards, as
  chosen in settings (all by default; saved on the device). A timer shows the time
  spent in the session, which is added to today's total when the session ends or you
  leave. See [Leitner vs SM-2](#leitner-vs-sm-2) below.
- **Read aloud**: a speaker button on the card in review and study reads the side on
  screen with the browser's speech synthesis. The voice follows the deck's language
  (English, Russian, Kazakh or other), set on the new-deck form or the deck page; a
  browser without a voice for that language uses its default one.
- **Study mode**: flip cards and move between them, with shuffle and **Reverse**
  (show the answer first and guess the question) options that are remembered
  between visits
- **Keyboard shortcuts** (shown on screen; `?` opens a dialog listing them all):

  | Mode     | Keys                                                                          |
  | -------- | ----------------------------------------------------------------------------- |
  | Review   | `Space` show answer · `1` I didn't · `2` I knew it · `U` undo (SM-2: `1`–`4` Again / Hard / Good / Easy) |
  | Study    | `Space` flip · `←` / `→` previous / next · `S` shuffle on/off · `R` reverse on/off |
  | Anywhere | `?` keyboard shortcuts · `Esc` close the dialog                               |

- **Quiz mode**: up to 10 random multiple-choice questions, using other cards'
  answers as wrong options, with a score at the end
- **Dashboard**: decks, cards, cards due today, new cards and cards per Leitner box,
  plus:
  - **Daily goal**: a progress bar towards your goal (20 cards a day by default,
    1–500, changed on the settings page)
  - **Study streak**: days in a row with at least one review (it stays alive until
    the end of a day you haven't studied yet), your longest streak, cards
    reviewed today and minutes studied today
  - **Local study days**: a day starts at midnight in your own time zone (saved
    from the browser when you register, changeable in settings), so a review
    at 00:30 counts for the new day. Without a time zone the server uses UTC.
  - **This week**: cards reviewed in the last 7 days, with the change against the 7
    days before (▲ more / ▼ fewer) and the share answered right
  - **Coming up**: cards that come due tomorrow and in the next 7 days
  - **Activity heatmap**: the last 30 days, GitHub-style, darker for more reviews
    (1–4, 5–9, 10–19 and 20+ cards a day)
- **Accuracy**: the deck page shows how many review answers were right and wrong
- **Deck progress**: each deck page has a progress section with a bar of its cards per
  Leitner box, a line chart of review accuracy per day over the last 30 days (hover a
  day for its numbers; a table for screen readers) and the 5 hardest cards.
  **Practice hardest cards** starts a review of the deck's 10 most-missed cards, due or
  not.
- **Empty states** that explain what to do next when there are no decks, no cards
  or no cards due
- **Cold starts on the free plan**: the decks list and dashboard show placeholder
  cards in their own layout while the data loads. If the first API call takes longer
  than 5 seconds, a note says "Waking up the server, this can take up to a minute on
  the free plan" until the server answers.
- **Install on your phone**: the app is a PWA with a web app manifest, icons and an
  Angular service worker, so it can be added to the home screen and opens without
  the browser bar. Browsers that offer installing (Chrome, Edge, Android) get an
  **Install app** button in the navbar; it doesn't appear anywhere else. On iPhone,
  use Safari's **Share → Add to Home Screen**. The service worker caches only the
  app's own static files (HTML, JS, CSS, fonts, icons), never API responses, and
  runs only in production builds.
- **Dark mode**: toggle in the navbar (follows your system setting until you choose)
- **API docs**: OpenAPI schema and Swagger UI at `/api/docs/`
- **Django admin** for editing decks, cards and review progress
- **Tests and CI**: backend unit tests (on SQLite and PostgreSQL) with a coverage
  report, frontend unit tests (Vitest), Playwright end-to-end tests, the Angular
  build, linting (ruff, ESLint, Prettier), `check --deploy`, the production
  Docker images and Lighthouse CI (performance ≥ 90 and accessibility ≥ 95 on the
  landing and decks pages, median of 3 runs), all run by GitHub Actions
- **Production ready**: settings from environment variables, PostgreSQL via
  `DATABASE_URL`, gunicorn + WhiteNoise, HTTPS-only cookies and HSTS, JSON logs,
  a `/api/health/` endpoint, non-root Docker images and a
  [deployment guide](DEPLOYMENT.md)
- **One-click hosting**: a Render Blueprint (`render.yaml`) for the API, a free Neon
  PostgreSQL database, and `frontend/vercel.json` for the frontend. Favicon, a page
  title per route and Open Graph tags for link previews.
- **Demo data**: `python manage.py seed_demo` creates the user `demo` (password
  `exam-prep-demo`) with three sample decks, card progress and a study streak
- **Database tools**: `manage.py copy_database --from <url> --to <url>` copies all app
  data (users with their password hashes, settings, decks, cards, progress, stars and
  study history) to another database, keeping ids; it migrates the target first,
  refuses a target that has data unless `--force`, and `--dry-run` only prints the row
  counts. `manage.py check_database [--url <url>]` shows the host (never the
  password), server version, migration status and rows per table. See
  [Move to Neon](DEPLOYMENT.md#move-to-neon).

## Deploy

**API on Render, database on Neon, frontend on Vercel.** [DEPLOYMENT.md](DEPLOYMENT.md)
walks through it click by click.

1. Render: **New → Blueprint**, pick this repository, paste the Neon connection string
   into `DATABASE_URL` and the Vercel URL into `CORS_ALLOWED_ORIGINS` and
   `DJANGO_CSRF_TRUSTED_ORIGINS`.
2. Vercel: import the repository with **Root Directory** `frontend`, and set
   `API_URL` to `https://<your-api>.onrender.com/api`.
3. Run `seed_demo` once against the Neon database for a demo account.

## Stack

| Part     | Tech                                                                    | Folder           |
| -------- | ----------------------------------------------------------------------- | ---------------- |
| Backend  | Python 3.12+, Django 6, Django REST Framework, simplejwt, pypdf, drf-spectacular; gunicorn, WhiteNoise and PostgreSQL in production | `backend/`       |
| Frontend | Angular 21 (standalone components, zoneless), Node 24                   | `frontend/`      |
| E2E      | Playwright (Chromium)                                                   | `frontend/e2e/`  |
| Docker   | Docker Compose: a quick local stack, and a production stack with PostgreSQL, gunicorn and nginx | `docker-compose.yml`, `docker-compose.prod.yml` |

## Quick start with Docker

With Docker installed, one command builds and starts everything:

```bash
docker compose up --build
```

- App: http://localhost:4200
- API: http://localhost:8000/api/ (interactive docs at http://localhost:8000/api/docs/)

The SQLite database is stored in the `backend-data` volume, so your decks
survive restarts. `docker compose down -v` deletes it. The backend runs with
`DEBUG=1` and a development secret key, so this setup is for trying the app
locally, not for production.

## Production stack with Docker Compose

`docker-compose.prod.yml` runs the production images: PostgreSQL 17, the API on
gunicorn (`DEBUG=0`, non-root, migrations applied on start) and the Angular build
on nginx.

```bash
cp .env.prod.example .env.prod   # fill in DJANGO_SECRET_KEY and POSTGRES_PASSWORD
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

- App: http://localhost:4200
- API: http://localhost:8000/api/ (health check at `/api/health/`)

`.env.prod` is git-ignored; never commit it. The example turns the HTTPS redirect
off so the stack works on `http://localhost`. On a real server put an HTTPS proxy
in front, set `DJANGO_SECURE_SSL_REDIRECT=1` and set `DJANGO_ALLOWED_HOSTS`,
`CORS_ALLOWED_ORIGINS` and `API_URL` to your domains. The database lives in the
`postgres-data` volume. Hosted options are in [DEPLOYMENT.md](DEPLOYMENT.md).

## Running locally

### Backend (http://localhost:8000)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin/
python manage.py seed_demo         # optional: user "demo" / "exam-prep-demo" with sample decks
python manage.py runserver
```

Run the tests with `python manage.py test`, and the linter with
`ruff check .` (after `pip install -r requirements-dev.txt`).

Coverage (backend code, tests and migrations excluded) is 98% as of 2026-12-20.
CI fails if it drops below 95% and writes the full table to the run summary.
To see it locally:

```bash
pip install -r requirements-dev.txt
coverage run manage.py test
coverage report        # or: coverage html, then open htmlcov/index.html
```

Settings come from environment variables. For local development you don't need
any, but you can put them in `backend/.env` (git-ignored): copy
`backend/.env.example`, which documents every variable. The main ones:

| Variable                 | Default                    | Purpose                                     |
| ------------------------ | -------------------------- | ------------------------------------------- |
| `DJANGO_DEBUG`           | `1`                        | `0` for production (the Docker image's default) |
| `DJANGO_SECRET_KEY`      | dev-only key with DEBUG on | Required when `DJANGO_DEBUG=0`: the app refuses to start without it |
| `DJANGO_ALLOWED_HOSTS`   | `localhost,127.0.0.1`      | Host names the API answers to (on Render, `RENDER_EXTERNAL_HOSTNAME` is added automatically) |
| `CORS_ALLOWED_ORIGINS`   | Angular dev server         | Comma-separated origins allowed to call the API (a trailing slash is ignored) |
| `CORS_ALLOWED_ORIGIN_REGEXES` | *(empty)*             | Regexes for more origins, e.g. Vercel preview URLs |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | *(empty)*             | Origins trusted for CSRF-protected forms    |
| `DATABASE_URL`           | *(empty: SQLite)*          | e.g. `postgres://user:pass@host:5432/db`    |
| `DJANGO_DB_NAME`         | `backend/db.sqlite3`       | Path of the SQLite database                 |
| `DJANGO_LOG_LEVEL`, `DJANGO_LOG_FORMAT` | `INFO`, plain (JSON with DEBUG off) | Console logging |
| `DJANGO_AUTH_THROTTLE`   | `1`                        | `0` turns off the rate limits               |
| `AUTH_LOGIN_RATE` etc.   | see `.env.example`         | Auth rate limits per IP                     |
| `SHARED_DECK_RATE`       | `60/minute`                | Rate limit per IP for `/api/shared/`        |

With `DJANGO_DEBUG=0` the app also redirects HTTP to HTTPS (behind a proxy that
sets `X-Forwarded-Proto`), marks cookies secure and sends HSTS. Check a
production configuration with `python manage.py check --deploy`. See
[DEPLOYMENT.md](DEPLOYMENT.md) for hosting it.

Interactive API docs: http://localhost:8000/api/docs/ (schema at `/api/schema/`).

### Frontend (http://localhost:4200)

```bash
cd frontend
npm install
npm start              # ng serve
npm run build          # production build in dist/ (set API_URL, see below)
npm test -- --watch=false   # unit tests (Vitest)
npm run lint           # ESLint (angular-eslint)
npm run format         # Prettier (npm run format:check only checks)
```

`ng serve` and the tests use the API at `http://localhost:8000/api`
(`src/environments/environment.development.ts`). For a production build, set
the API's URL when building, for example
`API_URL=https://exam-prep-api.onrender.com/api npm run build`. Without it the
build also uses `http://localhost:8000/api`. `SITE_URL` (or Vercel's production
URL) makes the Open Graph image URL absolute for link previews.

The service worker is on only in production builds (`npm run build`), so
`ng serve` always serves fresh files. `nginx.conf` and `vercel.json` send
`ngsw-worker.js` and `ngsw.json` with `Cache-Control: no-cache`, so installed apps
pick up a new deploy.

`npm run screenshots` retakes the README screenshots with the `seed_demo` data.

Open http://localhost:4200, click **Register** to create an account, then
create a deck from your notes.

### End-to-end tests (Playwright)

The E2E tests in `frontend/e2e/` drive a real browser through registering,
creating decks, editing cards, reviewing, studying, export/import and dark mode.
`accessibility.spec.ts` also runs axe (`@axe-core/playwright`, WCAG 2.1 A and AA) on
the main pages in both themes and fails on any violation.
Playwright starts both servers itself. The backend gets a fresh throwaway
database (`backend/e2e.sqlite3`) with auth throttling off.

```bash
# once: backend virtualenv as above, then
cd frontend
npm install
npx playwright install chromium
npm run e2e                     # headless
npx playwright test --headed    # watch it run
npx playwright show-report      # after a failure in CI-style runs
```

Ports 8000 and 4200 must be free. The backend comes from `backend/.venv` if it
exists, otherwise from `python` on your PATH (set `E2E_PYTHON` to choose).

> Upgrading an older database: decks created before accounts existed are given
> to the first superuser (or to an inactive `legacy` user if there is none) by
> migration `0003_deck_owner`.

## Authentication

The API uses JWT ([djangorestframework-simplejwt](https://github.com/jazzband/djangorestframework-simplejwt)).
Every endpoint except register, login, refresh and the API docs needs this header:

```
Authorization: Bearer <access token>
```

Access tokens last 1 hour and refresh tokens 7 days. The Angular app stores both
in `localStorage`. An HTTP interceptor adds the header and refreshes an expired
access token once before logging you out. Deck pages are protected by a route
guard that sends you to `/login`.

Login (10/minute), register (20/hour), refresh (30/minute) and password change
(10/minute, `AUTH_PASSWORD_RATE`) are rate-limited per IP, and so are the public
shared-deck endpoints (60/minute, `SHARED_DECK_RATE`). Over the limit, the API
answers `429 Too Many Requests` with a `Retry-After` header.

```bash
curl -X POST localhost:8000/api/auth/register/ -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "a-long-password"}'
curl -X POST localhost:8000/api/auth/login/ -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "a-long-password"}'
# {"refresh": "...", "access": "..."}
```

## Leitner vs SM-2

Each user picks how review dates are worked out on the settings page. Both methods are
spaced repetition: a card you know comes back after longer and longer breaks, a card
you miss comes back soon. They differ in how much they adapt to each card.

|                        | Leitner boxes (default)                          | SM-2                                                    |
| ---------------------- | ------------------------------------------------ | ------------------------------------------------------- |
| You answer             | I knew it / I didn't                             | Again / Hard / Good / Easy (grades 1, 3, 4, 5 of 0–5)   |
| What a card remembers  | Its box, 1–5                                     | Its ease factor, interval and correct answers in a row  |
| Breaks between reviews | Fixed per box: 1, 2, 4, 7, 14 days               | 1 day, 6 days, then the last interval × the ease factor  |
| Good for               | Simple, predictable; a few weeks before an exam  | Long-term learning; easy cards drift months apart       |

Each user has their own progress on each card (`CardProgress`). Both states are kept up
to date on every answer, so switching methods never loses anything; the chosen method
only decides the next review date. (A Leitner answer counts as SM-2 grade 4 when right
and 1 when wrong.)

### Leitner boxes

Progress is a box 1–5 and a `next_review` date.

- A card you have never reviewed is **new** and due right away.
- **I knew it** moves the card up one box (box 5 stays in box 5).
  **I didn't** sends it back to box 1.
- After an answer, the card's next review is set from its new box:

| Box | Next review in |
| --- | -------------- |
| 1   | 1 day          |
| 2   | 2 days         |
| 3   | 4 days         |
| 4   | 7 days         |
| 5   | 14 days        |

A new card answered correctly goes to box 2 (due in 2 days). A new card answered
wrong stays in box 1 (due tomorrow). The review page shows only the cards whose
`next_review` is today or earlier.

### SM-2

SuperMemo 2 (Piotr Woźniak, 1987), in `backend/decks/sm2.py`. Each card starts with an
ease factor of 2.5. An answer is graded 0–5, and 3 or more counts as remembered:

- **Remembered**: the first interval is 1 day, the second 6 days, then the previous
  interval times the ease factor (rounded). 6 days at ease 2.5 becomes 15, then 38.
- **Forgotten** (0–2): the card starts over with a 1-day interval.
- After every answer the ease factor changes by 0.1 − (5 − q) × (0.08 + (5 − q) × 0.02):
  Easy (5) adds 0.1, Good (4) keeps it, Hard (3) takes 0.14 off and Again (1) 0.54. It
  never drops below 1.3, so even the hardest card's breaks keep growing.

## API

All endpoints are under `/api/` and use JSON. The full, interactive reference
is at `/api/docs/`.

JSON export format (also accepted by import):

```json
{
  "format": "exam-prep-deck",
  "version": 1,
  "exported_at": "2026-12-15T10:00:00+00:00",
  "title": "Biology",
  "description": "Lecture 3",
  "cards": [{ "question": "Cell", "answer": "unit of life" }]
}
```

CSV export: a `question,answer` header row and one card per row. CSV has no
title, so importing a CSV uses the file name unless you send `title`.

| Method                  | Endpoint                     | Auth | Description                                                     |
| ----------------------- | ---------------------------- | ---- | --------------------------------------------------------------- |
| GET                     | `/api/health/`               | –    | `{"status": "ok", "database": "ok"}`, or 503 if the database is down |
| POST                    | `/api/auth/register/`        | –    | Create an account (`username`, `password`, optional `email` and `timezone`) |
| POST                    | `/api/auth/login/`           | –    | Get `access` + `refresh` tokens                                 |
| POST                    | `/api/auth/refresh/`         | –    | Body `{"refresh": "..."}`: get a new `access` token             |
| GET                     | `/api/auth/me/`              | ✓    | The current user                                                |
| GET, PATCH              | `/api/auth/settings/`        | ✓    | Your settings: `{"daily_goal": 20, "timezone": "Asia/Qyzylorda", "language": "kk", "algorithm": "leitner"}` (goal 1–500, IANA zone or `""` for UTC, language `en`, `ru`, `kk` or `""`, algorithm `leitner` or `sm2`) |
| POST                    | `/api/auth/password/`        | ✓    | `current_password`, `new_password`: change your password (`204`) |
| GET                     | `/api/auth/export/`          | ✓    | Download all your data as JSON: account, settings, decks, cards, stars, progress, study history |
| POST                    | `/api/auth/delete/`          | ✓    | Body `{"password": "..."}`: delete your account and all its data (`204`) |
| GET                     | `/api/docs/`                 | –    | Swagger UI (OpenAPI schema at `/api/schema/`)                   |
| GET, POST               | `/api/decks/`                | ✓    | List your decks, 20 per page (`?page=`, `?page_size=` up to 100, `?tag=`, `?search=`) / create one (`title`, `description`, `tags`, optional `language`: `en`, `ru`, `kk`, `other` or `""`) |
| GET, PUT, PATCH, DELETE | `/api/decks/<id>/`           | ✓    | Read, update or delete one of your decks (`{"is_public": true}` shares it) |
| GET                     | `/api/decks/<id>/cards/`     | ✓    | List the cards in a deck                                        |
| POST                    | `/api/decks/<id>/duplicate/` | ✓    | Copy a deck with its tags and cards (not review progress)       |
| POST                    | `/api/decks/<id>/generate/`  | ✓    | JSON `{"notes": "..."}` or multipart `file` (.txt/.md/.pdf): create cards |
| GET                     | `/api/decks/<id>/export/?format=json\|csv` | ✓ | Download the deck (JSON is the default)              |
| POST                    | `/api/decks/import/`         | ✓    | Multipart `file` (.json/.csv export, optional `title`) or a JSON body: new deck |
| POST                    | `/api/decks/import/quizlet/` | ✓    | `title`, `text`, optional `separator` (Tab) and `row_separator` (new line): new deck; returns `imported`, `skipped`, `duplicates` |
| POST                    | `/api/decks/import/anki/`    | ✓    | Multipart `file` (.apkg, max 20 MB), optional `title`: new deck from the basic notes |
| GET                     | `/api/decks/<id>/stats/`     | ✓    | Cards per box, accuracy per day over the last 30 days and the 10 hardest cards |
| POST                    | `/api/decks/<id>/cards/bulk-delete/` | ✓ | Body `{"ids": [1, 2]}`: delete those cards of the deck; returns `{"deleted": 2}` |
| GET                     | `/api/decks/<id>/quiz/?n=10` | ✓    | `n` random cards as multiple-choice questions (1–50)            |
| GET                     | `/api/decks/<id>/review/`    | ✓    | Cards due for review today, with their current box (`?starred=true`: starred cards only; `?hardest=true`: the 10 most-missed cards, due or not) |
| POST                    | `/api/decks/<id>/share/regenerate/` | ✓ | Give the deck a new `share_slug`; the old link stops working |
| GET                     | `/api/shared/<slug>/`        | –    | A shared deck and its cards (`404` if it isn't shared)          |
| POST                    | `/api/shared/<slug>/copy/`   | ✓    | Copy a shared deck and its cards into your decks (no progress)  |
| GET, POST               | `/api/cards/`                | ✓    | List your cards / create one (`deck`, `question`, `answer`, optional `hint` and `image_url`) |
| GET, PUT, PATCH, DELETE | `/api/cards/<id>/`           | ✓    | Read, edit or delete a card; PATCH `deck` moves it to another of your decks |
| POST                    | `/api/cards/<id>/answer/`    | ✓    | Body `{"correct": true \| false}` or `{"grade": 0-5}` (SM-2): record a review answer; returns the box, `next_review` and SM-2 state |
| POST                    | `/api/cards/<id>/undo/`      | ✓    | Take back the last answer on the card (`409` if there is none)  |
| POST                    | `/api/cards/<id>/star/`      | ✓    | Body `{"starred": true \| false}`, or empty to toggle: star a card |
| GET                     | `/api/stats/`                | ✓    | Totals, cards due today, tomorrow and this week, cards per box, streaks, daily goal, minutes studied today, 30-day activity, this week against last week and accuracy per deck |
| POST                    | `/api/stats/time/`           | ✓    | Body `{"seconds": 90}` (1–14400): add time spent reviewing to today's total |

API error messages follow the `Accept-Language` header: `ru` and `kk` get Russian and
Kazakh, anything else English.

Another user's decks and cards return `404`. Requests without a token return `401`.

The decks list is paginated:

```json
{ "count": 23, "next": "http://localhost:8000/api/decks/?page=2", "previous": null, "results": [...] }
```

Each deck, in the list and from `/api/decks/<id>/`, includes `card_count` and
`due_count`: the cards due for review today in your time zone, the same cards
`/review/` returns. Both counts come from the same database query as the decks, so
a page costs the same few queries whether it holds 1 deck or 100 (a test checks this
with `assertNumQueries`):

```json
{ "id": 1, "title": "Biology", "description": "", "tags": ["biology"], "owner": "alice",
  "created_at": "2026-12-19T10:00:00Z", "card_count": 12, "due_count": 5,
  "is_public": false, "show_owner": false, "share_slug": "Xox3Oq1Gi4pQ" }
```

`is_public` turns the share link on or off, and `show_owner` decides whether the share
page shows your username. `share_slug` is 12 random URL-safe characters (72 bits), made
when the deck is created; it can't be chosen, only replaced with a new random one by
`POST /api/decks/<id>/share/regenerate/`.
`GET /api/shared/<slug>/` needs no token and returns only what the share page shows:

```json
{ "slug": "Xox3Oq1Gi4pQ", "title": "Biology", "description": "", "tags": ["biology"],
  "owner": null, "created_at": "2026-12-19T10:00:00Z", "card_count": 12,
  "cards": [{ "question": "Cell", "answer": "unit of life", "hint": "" }, ...] }
```

Limits: deck titles 200 characters, descriptions 1000, at most 10 tags of 30
characters each (stored lowercase); card questions 500, answers 2000, hints 300.
Notes passed to `generate` that produce over-long cards are skipped and counted in
`skipped`.

Examples (with `TOKEN` set to an access token):

```bash
AUTH="Authorization: Bearer $TOKEN"

curl -X POST localhost:8000/api/decks/1/generate/ -H "$AUTH" \
  -H "Content-Type: application/json" \
  -d '{"notes": "Osmosis - movement of water\nQ: Unit of force?\nA: Newton"}'
# {"created": 2, "skipped": 0, "cards": [...]}

curl -X POST localhost:8000/api/decks/1/generate/ -H "$AUTH" -F "file=@lecture.md"

curl -X POST localhost:8000/api/decks/1/generate/ -H "$AUTH" -F "file=@lecture.pdf"

curl "localhost:8000/api/decks/1/export/?format=csv" -H "$AUTH" -o biology.csv
curl -X POST localhost:8000/api/decks/import/ -H "$AUTH" -F "file=@biology.csv" -F "title=Biology copy"
# {"id": 2, "title": "Biology copy", ..., "imported": 12}

curl "localhost:8000/api/decks/?tag=biology" -H "$AUTH"
curl "localhost:8000/api/decks/?search=cell%20midterm" -H "$AUTH"   # every word must match
curl -X POST localhost:8000/api/decks/1/duplicate/ -H "$AUTH"
# {"id": 3, "title": "Biology (copy)", "tags": ["biology"], ..., "card_count": 12, "due_count": 12}

curl localhost:8000/api/decks/1/review/ -H "$AUTH"
# {"deck": 1, "due_count": 2, "cards": [{"id": 3, "question": "...", "answer": "...", "box": null, "next_review": null}, ...]}

curl -X POST localhost:8000/api/cards/3/answer/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"correct": true}'
# {"card": 3, "box": 2, "next_review": "2026-12-16"}

curl -X PATCH localhost:8000/api/auth/settings/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"daily_goal": 30, "timezone": "Asia/Qyzylorda"}'
# {"daily_goal": 30, "timezone": "Asia/Qyzylorda"}

curl localhost:8000/api/stats/ -H "$AUTH"
# {"total_decks": 1, "total_cards": 2, "due_today": 1, "new_cards": 1,
#  "cards_per_box": {"1": 0, "2": 1, "3": 0, "4": 0, "5": 0},
#  "current_streak": 3, "longest_streak": 5, "reviewed_today": 1, "daily_goal": 20,
#  "activity": [{"date": "2026-11-18", "reviewed": 0, "correct": 0}, ..., {"date": "2026-12-17", "reviewed": 1, "correct": 1}],
#  "decks": [{"deck": 1, "title": "Biology", "correct": 1, "wrong": 0, "accuracy": 1.0}]}
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, tests and commit style, and
[CHANGELOG.md](CHANGELOG.md) for what changed when.

## License

[MIT](LICENSE)
