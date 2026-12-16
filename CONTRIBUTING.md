# Contributing

Thanks for helping with exam-prep. This guide covers local setup, tests and commit style.

## Setup

Backend (Python 3.12+):

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

Frontend (Node 24):

```bash
cd frontend
npm ci
npm start            # http://localhost:4200
```

Or run both with Docker: `docker compose up --build`.

## Running tests

| What | Command |
|---|---|
| Backend tests | `cd backend && .venv/bin/python manage.py test` |
| Angular build | `cd frontend && npx ng build` |
| E2E tests | `cd frontend && npx playwright install chromium && npm run e2e` |

The E2E run starts its own backend on a throwaway database and the dev server, so nothing else needs to be running.
CI runs all three on every push that touches `backend/` or `frontend/`.

## Commit style

- One logical change per commit.
- Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `test:`, `docs:`, `ci:`, `chore:`.
- Keep the subject short and in the imperative ("add deck tags", not "added deck tags").
- Backend tests must pass after every backend commit, and the Angular app must build after every frontend commit.
- Add or update tests with each backend change.

## Pull requests

Open a pull request against `main`, describe what changed and how you tested it, and make sure CI is green.
