import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { catchError, map, of, switchMap } from 'rxjs';

import { ApiService } from '../../core/api.service';

const EXAMPLE_NOTES = `Photosynthesis - process plants use to turn light into energy
Mitochondria: powerhouse of the cell
Q: What molecule carries genetic information?
A: DNA`;

@Component({
  selector: 'app-deck-create',
  imports: [FormsModule],
  templateUrl: './deck-create.html',
  styleUrl: './deck-create.css',
})
export class DeckCreate {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  protected title = '';
  protected description = '';
  protected notes = '';
  protected readonly placeholder = EXAMPLE_NOTES;
  protected readonly saving = signal(false);
  protected readonly error = signal('');

  protected submit(): void {
    if (!this.title.trim()) {
      this.error.set('Give your deck a title.');
      return;
    }
    this.saving.set(true);
    this.error.set('');

    this.api
      .createDeck({ title: this.title.trim(), description: this.description.trim() })
      .pipe(
        switchMap((deck) => {
          if (!this.notes.trim()) {
            return of(deck);
          }
          return this.api.generateCards(deck.id, this.notes).pipe(
            map(() => deck),
            // Keep the deck even if no cards could be parsed; pass the message along.
            catchError((err: HttpErrorResponse) => {
              this.error.set(err.error?.notes?.[0] ?? 'Could not generate cards.');
              return of(deck);
            }),
          );
        }),
      )
      .subscribe({
        next: (deck) => {
          this.saving.set(false);
          this.router.navigate(['/decks', deck.id], {
            state: { warning: this.error() || null },
          });
        },
        error: () => {
          this.saving.set(false);
          this.error.set('Could not create the deck. Is the backend running?');
        },
      });
  }
}
