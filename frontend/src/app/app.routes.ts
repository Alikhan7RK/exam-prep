import { Routes } from '@angular/router';

import { DeckCreate } from './pages/deck-create/deck-create';
import { DeckDetail } from './pages/deck-detail/deck-detail';
import { DeckList } from './pages/deck-list/deck-list';
import { Login } from './pages/login/login';
import { Quiz } from './pages/quiz/quiz';
import { Register } from './pages/register/register';
import { Study } from './pages/study/study';

export const routes: Routes = [
  { path: 'login', component: Login, title: 'Log in · exam-prep' },
  { path: 'register', component: Register, title: 'Register · exam-prep' },
  { path: '', component: DeckList, title: 'Decks · exam-prep' },
  { path: 'decks/new', component: DeckCreate, title: 'New deck · exam-prep' },
  { path: 'decks/:id', component: DeckDetail, title: 'Deck · exam-prep' },
  { path: 'decks/:id/study', component: Study, title: 'Study · exam-prep' },
  { path: 'decks/:id/quiz', component: Quiz, title: 'Quiz · exam-prep' },
  { path: '**', redirectTo: '' },
];
