# exam-prep

[![Backend tests](https://github.com/Alikhan7RK/exam-prep/actions/workflows/backend.yml/badge.svg)](https://github.com/Alikhan7RK/exam-prep/actions/workflows/backend.yml)
[![Frontend build](https://github.com/Alikhan7RK/exam-prep/actions/workflows/frontend.yml/badge.svg)](https://github.com/Alikhan7RK/exam-prep/actions/workflows/frontend.yml)

Paste your lecture notes, get flashcards and a quiz.

**exam-prep** turns plain-text lecture notes into a deck of flashcards using a
simple rule-based parser (no AI APIs, no keys), then lets you study them and
test yourself with multiple-choice quizzes.

## Features

- **Decks**: create, list and delete decks of flashcards
- **Generate from notes**: paste notes and get one card per line:
  - `Term - definition` (also `–` and `—`)
  - `Term: definition`
  - `Q: question` followed by `A: answer`
  - List markers (`-`, `*`, `•`, `1.`) are stripped; other lines are ignored
- **Study mode**: flip cards (click, Space or Enter), next/previous (arrow keys), shuffle
- **Quiz mode**: up to 10 random multiple-choice questions, using other cards'
  answers as wrong options, with a score at the end
- **Django admin** for editing decks and cards
- **CI**: GitHub Actions run the backend tests and build the Angular app

## Stack

| Part     | Tech                                         | Folder      |
| -------- | -------------------------------------------- | ----------- |
| Backend  | Python 3.12+, Django 6, Django REST Framework | `backend/`  |
| Frontend | Angular 21 (standalone components), Node 24  | `frontend/` |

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

## API

All endpoints are under `/api/` and use JSON.

| Method                | Endpoint                         | Description                                          |
| --------------------- | -------------------------------- | ---------------------------------------------------- |
| GET, POST             | `/api/decks/`                    | List decks / create a deck (`title`, `description`)  |
| GET, PUT, PATCH, DELETE | `/api/decks/<id>/`             | Read, update or delete a deck                        |
| GET                   | `/api/decks/<id>/cards/`         | List the cards in a deck                             |
| POST                  | `/api/decks/<id>/generate/`      | Body `{"notes": "..."}`: parse notes and create cards |
| GET                   | `/api/decks/<id>/quiz/?n=10`     | `n` random cards as multiple-choice questions (1–50) |
| GET, POST             | `/api/cards/`                    | List cards / create a card (`deck`, `question`, `answer`) |
| GET, PUT, PATCH, DELETE | `/api/cards/<id>/`             | Read, update or delete a card                        |

Example:

```bash
curl -X POST localhost:8000/api/decks/1/generate/ \
  -H "Content-Type: application/json" \
  -d '{"notes": "Osmosis - movement of water\nQ: Unit of force?\nA: Newton"}'
# {"created": 2, "cards": [...]}

curl "localhost:8000/api/decks/1/quiz/?n=5"
# {"deck": 1, "questions": [{"card_id": 3, "question": "...", "options": [...], "answer": "..."}]}
```

## License

[MIT](LICENSE)
