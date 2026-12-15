# exam-prep

[![Backend tests](https://github.com/Alikhan7RK/exam-prep/actions/workflows/backend.yml/badge.svg)](https://github.com/Alikhan7RK/exam-prep/actions/workflows/backend.yml)
[![Frontend build](https://github.com/Alikhan7RK/exam-prep/actions/workflows/frontend.yml/badge.svg)](https://github.com/Alikhan7RK/exam-prep/actions/workflows/frontend.yml)

Paste your lecture notes, get flashcards and a quiz.

**exam-prep** turns plain-text lecture notes into a deck of flashcards using a
simple rule-based parser (no AI APIs, no keys). You can then study the cards,
review them with Leitner spaced repetition and test yourself with
multiple-choice quizzes.

## Features

- **Accounts**: register and log in with JWT. Each user only sees their own decks.
- **Decks**: create, list, search, sort and delete decks of flashcards
- **Generate from notes**: paste notes, or upload a `.txt` / `.md` file (max 1 MB, UTF-8),
  and get one card per line:
  - `Term - definition` (also `–` and `—`)
  - `Term: definition`
  - `Q: question` followed by `A: answer`
  - List markers (`-`, `*`, `•`, `1.`) and Markdown bold (`**`, `__`) are stripped;
    other lines are ignored
- **Edit cards**: fix or delete any card on the deck page
- **Review mode (Leitner boxes)**: see the cards due today, reveal the answer and press
  "I knew it" or "I didn't". See [Leitner review](#leitner-review) below.
- **Study mode**: flip cards (click, Space or Enter), next/previous (arrow keys), shuffle
- **Quiz mode**: up to 10 random multiple-choice questions, using other cards'
  answers as wrong options, with a score at the end
- **Dashboard**: decks, cards, cards due today, new cards and cards per Leitner box
- **Django admin** for editing decks, cards and review progress
- **CI**: GitHub Actions run the backend tests and build the Angular app

## Stack

| Part     | Tech                                         | Folder      |
| -------- | -------------------------------------------- | ----------- |
| Backend  | Python 3.12+, Django 6, Django REST Framework | `backend/`  |
| Frontend | Angular 21 (standalone components), Node 24  | `frontend/` |

## Quick start with Docker

With Docker installed, one command builds and starts everything:

```bash
docker compose up --build
```

- App: http://localhost:4200
- API: http://localhost:8000/api/ (interactive docs at http://localhost:8000/api/docs/)

The SQLite database is stored in the `backend-data` volume, so your decks
survive restarts. `docker compose down -v` deletes it. The backend runs
Django's development server with `DEBUG=1`, so this setup is for trying the
app locally, not for production. Set `DJANGO_SECRET_KEY` in your shell or a
`.env` file to override the default key.

## Running locally

### Backend (http://localhost:8000)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin/
python manage.py runserver
```

Run the tests with `python manage.py test`.

Optional environment variables: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (`1`/`0`),
`CORS_ALLOWED_ORIGINS` (comma-separated, defaults to the Angular dev server).

### Frontend (http://localhost:4200)

```bash
cd frontend
npm install
npm start          # ng serve
npm run build      # production build in dist/
```

The frontend expects the API at `http://localhost:8000/api`
(see `frontend/src/app/core/api.service.ts`).

Open http://localhost:4200, click **Register** to create an account, then
create a deck from your notes.

> Upgrading an older database: decks created before accounts existed are given
> to the first superuser (or to an inactive `legacy` user if there is none) by
> migration `0003_deck_owner`.

## Authentication

The API uses JWT ([djangorestframework-simplejwt](https://github.com/jazzband/djangorestframework-simplejwt)).
Every endpoint except register, login and refresh needs this header:

```
Authorization: Bearer <access token>
```

Access tokens last 1 hour and refresh tokens 7 days. The Angular app stores both
in `localStorage`. An HTTP interceptor adds the header and refreshes an expired
access token once before logging you out. Deck pages are protected by a route
guard that sends you to `/login`.

```bash
curl -X POST localhost:8000/api/auth/register/ -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "a-long-password"}'
curl -X POST localhost:8000/api/auth/login/ -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "a-long-password"}'
# {"refresh": "...", "access": "..."}
```

## Leitner review

Each user has their own progress on each card (`CardProgress`: box 1–5 and a
`next_review` date).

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

## API

All endpoints are under `/api/` and use JSON.

| Method                  | Endpoint                     | Auth | Description                                                     |
| ----------------------- | ---------------------------- | ---- | --------------------------------------------------------------- |
| POST                    | `/api/auth/register/`        | –    | Create an account (`username`, `password`, optional `email`)    |
| POST                    | `/api/auth/login/`           | –    | Get `access` + `refresh` tokens                                 |
| POST                    | `/api/auth/refresh/`         | –    | Body `{"refresh": "..."}`: get a new `access` token             |
| GET                     | `/api/auth/me/`              | ✓    | The current user                                                |
| GET, POST               | `/api/decks/`                | ✓    | List your decks / create one (`title`, `description`)           |
| GET, PUT, PATCH, DELETE | `/api/decks/<id>/`           | ✓    | Read, update or delete one of your decks                        |
| GET                     | `/api/decks/<id>/cards/`     | ✓    | List the cards in a deck                                        |
| POST                    | `/api/decks/<id>/generate/`  | ✓    | JSON `{"notes": "..."}` or multipart `file` (.txt/.md): create cards |
| GET                     | `/api/decks/<id>/quiz/?n=10` | ✓    | `n` random cards as multiple-choice questions (1–50)            |
| GET                     | `/api/decks/<id>/review/`    | ✓    | Cards due for review today, with their current box              |
| GET, POST               | `/api/cards/`                | ✓    | List your cards / create one (`deck`, `question`, `answer`)     |
| GET, PUT, PATCH, DELETE | `/api/cards/<id>/`           | ✓    | Read, edit or delete a card (it can't be moved to another deck) |
| POST                    | `/api/cards/<id>/answer/`    | ✓    | Body `{"correct": true \| false}`: record a review answer     |
| GET                     | `/api/stats/`                | ✓    | Totals, cards due today and cards per box                       |

Another user's decks and cards return `404`. Requests without a token return `401`.

Examples (with `TOKEN` set to an access token):

```bash
AUTH="Authorization: Bearer $TOKEN"

curl -X POST localhost:8000/api/decks/1/generate/ -H "$AUTH" \
  -H "Content-Type: application/json" \
  -d '{"notes": "Osmosis - movement of water\nQ: Unit of force?\nA: Newton"}'
# {"created": 2, "cards": [...]}

curl -X POST localhost:8000/api/decks/1/generate/ -H "$AUTH" -F "file=@lecture.md"

curl localhost:8000/api/decks/1/review/ -H "$AUTH"
# {"deck": 1, "due_count": 2, "cards": [{"id": 3, "question": "...", "answer": "...", "box": null, "next_review": null}, ...]}

curl -X POST localhost:8000/api/cards/3/answer/ -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"correct": true}'
# {"card": 3, "box": 2, "next_review": "2026-12-16"}

curl localhost:8000/api/stats/ -H "$AUTH"
# {"total_decks": 1, "total_cards": 2, "due_today": 1, "new_cards": 1,
#  "cards_per_box": {"1": 0, "2": 1, "3": 0, "4": 0, "5": 0}}
```

## License

[MIT](LICENSE)
