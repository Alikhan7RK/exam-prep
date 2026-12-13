import { Routes } from '@angular/router';

import { DeckCreate } from './pages/deck-create/deck-create';
import { DeckList } from './pages/deck-list/deck-list';

export const routes: Routes = [
  { path: '', component: DeckList, title: 'Decks Â· exam-prep' },
  { path: 'decks/new', component: DeckCreate, title: 'New deck · exam-prep' },
  { path: '**', redirectTo: '' },
];
