import { Routes } from '@angular/router';

import { authGuard, guestGuard } from './core/auth.guard';

// Each page is its own chunk, loaded when it is first opened, so the first page shows
// without the code of all the others.
export const routes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    loadComponent: () => import('./pages/landing/landing').then((m) => m.Landing),
    canActivate: [guestGuard],
    title: 'exam-prep · ' + $localize`Flashcards from your lecture notes`,
  },
  {
    path: 'login',
    loadComponent: () => import('./pages/login/login').then((m) => m.Login),
    canActivate: [guestGuard],
    title: $localize`Log in` + ' · exam-prep',
  },
  {
    path: 'register',
    loadComponent: () => import('./pages/register/register').then((m) => m.Register),
    canActivate: [guestGuard],
    title: $localize`Register` + ' · exam-prep',
  },
  // Public: anyone with the link can view a shared deck, logged in or not.
  {
    path: 'share/:slug',
    loadComponent: () => import('./pages/shared-deck/shared-deck').then((m) => m.SharedDeckPage),
    title: $localize`Shared deck` + ' · exam-prep',
  },
  {
    path: '',
    canActivateChild: [authGuard],
    children: [
      {
        path: 'decks',
        loadComponent: () => import('./pages/deck-list/deck-list').then((m) => m.DeckList),
        title: $localize`Decks` + ' · exam-prep',
      },
      {
        path: 'dashboard',
        loadComponent: () => import('./pages/dashboard/dashboard').then((m) => m.Dashboard),
        title: $localize`Dashboard` + ' · exam-prep',
      },
      {
        path: 'settings',
        loadComponent: () => import('./pages/settings/settings').then((m) => m.Settings),
        title: $localize`Settings` + ' · exam-prep',
      },
      {
        path: 'decks/new',
        loadComponent: () => import('./pages/deck-create/deck-create').then((m) => m.DeckCreate),
        title: $localize`New deck` + ' · exam-prep',
      },
      {
        path: 'decks/:id',
        loadComponent: () => import('./pages/deck-detail/deck-detail').then((m) => m.DeckDetail),
        title: $localize`Deck` + ' · exam-prep',
      },
      {
        path: 'decks/:id/study',
        loadComponent: () => import('./pages/study/study').then((m) => m.Study),
        title: $localize`Study` + ' · exam-prep',
      },
      {
        path: 'decks/:id/review',
        loadComponent: () => import('./pages/review/review').then((m) => m.Review),
        title: $localize`Review` + ' · exam-prep',
      },
      {
        path: 'decks/:id/quiz',
        loadComponent: () => import('./pages/quiz/quiz').then((m) => m.Quiz),
        title: $localize`Quiz` + ' · exam-prep',
      },
    ],
  },
  {
    path: '**',
    loadComponent: () => import('./pages/not-found/not-found').then((m) => m.NotFound),
    title: $localize`Page not found` + ' · exam-prep',
  },
];
