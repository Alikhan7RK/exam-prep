# Changelog

All notable changes to exam-prep, grouped by date. Entries are summarized from the git history.

## 2026-12-16

### Added
- Contributing guide, issue templates (bug report, feature request) and a pull request template.
- This changelog.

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
