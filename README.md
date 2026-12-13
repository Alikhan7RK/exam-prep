# exam-prep

Paste your lecture notes, get flashcards and a quiz.

**exam-prep** is a small web app that turns plain-text lecture notes into a
deck of flashcards using a simple rule-based parser (no AI APIs, no keys),
then lets you study them and test yourself with multiple-choice quizzes.

## Planned features

- Create decks of flashcards
- Paste notes and auto-generate cards from lines like:
  - `Term - definition`
  - `Term: definition`
  - `Q: question` / `A: answer`
- Study mode: flip cards, go next/previous
- Quiz mode: random multiple-choice questions with a final score
- REST API (Django + Django REST Framework)
- Angular frontend

## Stack

- Backend: Django + Django REST Framework (`backend/`)
- Frontend: Angular (`frontend/`)
