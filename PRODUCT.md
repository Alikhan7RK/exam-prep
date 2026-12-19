# Product

<!-- impeccable:product-schema 1 -->

Facts marked *(inferred)* come from the repository and the redesign brief of
2026-12-19, not from an interview. Correct them if they are wrong.

## Platform

web

## Users

Students preparing for exams *(inferred)*. They paste or upload their own lecture
notes, then come back for short review sessions, on a laptop at a desk or in a
library and on a phone in between *(inferred)*. Late-evening study before an exam is
a common scene, so both light and dark themes matter.

## Product Purpose

exam-prep turns plain-text lecture notes into flashcards and helps the user learn
them: study, Leitner-box review of the cards due today, and multiple-choice quizzes.
Success is a user who reviews their due cards every day and keeps a streak.

## Positioning

Cards come from the user's own notes through a simple rule-based parser: no AI, no
API keys, no account on another service. The review schedule is the classic Leitner
box (five boxes, 1/2/4/7/14 days), which the app shows openly instead of hiding.

## Operating Context

- Workflows: register, create a deck from notes or a file, review due cards, study,
  quiz, check the dashboard (goal, streak, heatmap, cards per box), manage settings.
- Free hosting: API on Render, frontend on Vercel; a `seed_demo` account exists for
  demos.

## Capabilities and Constraints

- Angular 21 (zoneless, signals), plain CSS per component, no UI library.
- Backend logic and API behaviour are out of scope for visual work.
- E2E tests (Playwright) locate elements by role, label and visible text, so labels,
  headings and button names are part of the contract.
- Light and dark themes, chosen by the user or by the system setting.

## Brand Commitments

- Name: exam-prep (lower case).
- The redesign of 2026-12-19 replaces the earlier generic blue look.

## Evidence on Hand

- Demo data from `python manage.py seed_demo` (networking, databases, Python basics).
- No testimonials, user counts or benchmarks exist; don't invent any.

## Product Principles

- The user's own notes are the material; the app never pretends to know more.
- Show the schedule: which box a card is in and when it comes back.
- Short daily sessions over long cramming; streaks and goals are encouragement, not
  pressure.

## Accessibility & Inclusion

- Keyboard shortcuts in review (Space, 1, 2) must keep working.
- Respect `prefers-reduced-motion`; text contrast at least WCAG AA in both themes.
