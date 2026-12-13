import { Routes } from '@angular/router';

import { DeckCreate } from './pages/deck-create/deck-create';
import { DeckDetail } from './pages/deck-detail/deck-detail';
import { DeckList } from './pages/deck-list/deck-list';

export const routes: Routes = [
  { path: '', component: DeckList, title: 'Decks Â· exam-prep' },
  { path: 'decks/new', component: DeckCreate, title: 'New deck · exam-prep' },
  { path: 'decks/:id', component: DeckDetail, title: 'Deck · exam-prep' },
  { path: '**', redirectTo: '' },
];
