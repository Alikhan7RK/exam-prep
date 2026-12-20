import { Routes } from '@angular/router';

import { authGuard, guestGuard } from './core/auth.guard';
import { Landing } from './pages/landing/landing';
import { Dashboard } from './pages/dashboard/dashboard';
import { DeckCreate } from './pages/deck-create/deck-create';
import { DeckDetail } from './pages/deck-detail/deck-detail';
import { DeckList } from './pages/deck-list/deck-list';
import { NotFound } from './pages/not-found/not-found';
import { Login } from './pages/login/login';
import { Quiz } from './pages/quiz/quiz';
import { Register } from './pages/register/register';
import { Review } from './pages/review/review';
import { Settings } from './pages/settings/settings';
import { SharedDeckPage } from './pages/shared-deck/shared-deck';
import { Study } from './pages/study/study';

export const routes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    component: Landing,
    canActivate: [guestGuard],
    title: 'exam-prep · Flashcards from your lecture notes',
  },
  { path: 'login', component: Login, canActivate: [guestGuard], title: 'Log in · exam-prep' },
  {
    path: 'register',
    component: Register,
    canActivate: [guestGuard],
    title: 'Register · exam-prep',
  },
  // Public: anyone with the link can view a shared deck, logged in or not.
  { path: 'share/:slug', component: SharedDeckPage, title: 'Shared deck · exam-prep' },
  {
    path: '',
    canActivateChild: [authGuard],
    children: [
      { path: 'decks', component: DeckList, title: 'Decks · exam-prep' },
      { path: 'dashboard', component: Dashboard, title: 'Dashboard · exam-prep' },
      { path: 'settings', component: Settings, title: 'Settings · exam-prep' },
      { path: 'decks/new', component: DeckCreate, title: 'New deck · exam-prep' },
      { path: 'decks/:id', component: DeckDetail, title: 'Deck · exam-prep' },
      { path: 'decks/:id/study', component: Study, title: 'Study · exam-prep' },
      { path: 'decks/:id/review', component: Review, title: 'Review · exam-prep' },
      { path: 'decks/:id/quiz', component: Quiz, title: 'Quiz · exam-prep' },
    ],
  },
  { path: '**', component: NotFound, title: 'Page not found · exam-prep' },
];
