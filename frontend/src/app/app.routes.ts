import { Routes } from '@angular/router';

import { DeckList } from './pages/deck-list/deck-list';

export const routes: Routes = [
  { path: '', component: DeckList, title: 'Decks · exam-prep' },
  { path: '**', redirectTo: '' },
];
