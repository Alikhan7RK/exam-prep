import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { catchError, map, of, switchMap } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { DeckLanguage, ImportResult } from '../../core/models';
import { DECK_LANGUAGES } from '../../shared/deck-languages';
import { httpErrorMessage } from '../../shared/http-error';
import { parseTags, tagsProblem } from '../../shared/tags';
import { QuizletImport } from './quizlet-import';

/** File types the backend can read, with their size limits (must match the API). */
export const SUPPORTED_FILE_TYPES = [
  { extension: '.txt', label: $localize`Plain text`, maxBytes: 1024 * 1024 },
  { extension: '.md', label: $localize`Markdown`, maxBytes: 1024 * 1024 },
  {
    extension: '.pdf',
    label: $localize`PDF (text-based, not scanned)`,
    maxBytes: 10 * 1024 * 1024,
  },
];

/** The largest .apkg the API reads (must match the API). */
const MAX_ANKI_BYTES = 20 * 1024 * 1024;

const EXAMPLE_NOTES = $localize`Photosynthesis - process plants use to turn light into energy
Mitochondria: powerhouse of the cell
Q: What molecule carries genetic information?
A: DNA
The {{nucleus}} holds the cell's DNA`;

@Component({
  selector: 'app-deck-create',
  imports: [ReactiveFormsModule, QuizletImport],
  templateUrl: './deck-create.html',
  styleUrl: './deck-create.css',
})
export class DeckCreate {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  protected readonly form = new FormGroup({
    title: new FormControl('', { nonNullable: true }),
    description: new FormControl('', { nonNullable: true }),
    tags: new FormControl('', { nonNullable: true }),
    language: new FormControl<DeckLanguage>('', { nonNullable: true }),
    notes: new FormControl('', { nonNullable: true }),
  });
  protected readonly languages = DECK_LANGUAGES;
  protected readonly source = signal<'paste' | 'file' | 'quizlet' | 'anki'>('paste');
  protected readonly ankiFile = signal<File | null>(null);
  protected readonly quizletText = signal('');
  protected readonly separator = signal('\t');
  protected readonly rowSeparator = signal('\n');
  protected readonly file = signal<File | null>(null);
  protected readonly placeholder = EXAMPLE_NOTES;
  protected readonly fileTypes = SUPPORTED_FILE_TYPES;
  protected readonly accept = SUPPORTED_FILE_TYPES.map((t) => t.extension).join(',');
  protected readonly saving = signal(false);
  protected readonly error = signal('');

  protected onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0] ?? null;
    this.error.set('');
    if (file) {
      const name = file.name.toLowerCase();
      const type = SUPPORTED_FILE_TYPES.find((t) => name.endsWith(t.extension));
      if (!type) {
        this.error.set($localize`Only .txt, .md and .pdf files are supported.`);
        input.value = '';
        this.file.set(null);
        return;
      }
      if (file.size > type.maxBytes) {
        const max = type.maxBytes / (1024 * 1024);
        this.error.set(
          $localize`File is too large (max ${max}:max: MB for ${type.extension}:type:).`,
        );
        input.value = '';
        this.file.set(null);
        return;
      }
    }
    this.file.set(file);
  }

  protected onAnkiSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0] ?? null;
    this.error.set('');
    if (file && !file.name.toLowerCase().endsWith('.apkg')) {
      this.error.set($localize`Choose an Anki deck package (.apkg).`);
      input.value = '';
      this.ankiFile.set(null);
      return;
    }
    if (file && file.size > MAX_ANKI_BYTES) {
      this.error.set($localize`File is too large (max 20 MB).`);
      input.value = '';
      this.ankiFile.set(null);
      return;
    }
    this.ankiFile.set(file);
  }

  protected submit(): void {
    const { title, description, tags: tagText, notes } = this.form.getRawValue();
    // An Anki deck can be named after its file.
    if (!title.trim() && this.source() !== 'anki') {
      this.error.set($localize`Give your deck a title.`);
      return;
    }
    const tags = parseTags(tagText);
    const tagError = tagsProblem(tags);
    if (tagError) {
      this.error.set(tagError);
      return;
    }
    if (this.source() === 'anki') {
      this.importAnki(title.trim(), description.trim(), tags);
      return;
    }
    if (this.source() === 'quizlet') {
      this.importQuizlet(title.trim(), description.trim(), tags);
      return;
    }
    const useFile = this.source() === 'file';
    const file = this.file();
    if (useFile && !file) {
      this.error.set($localize`Choose a .txt, .md or .pdf file to upload.`);
      return;
    }
    this.saving.set(true);
    this.error.set('');

    this.api
      .createDeck({
        title: title.trim(),
        description: description.trim(),
        tags,
        language: this.form.controls.language.value,
      })
      .pipe(
        switchMap((deck) => {
          if (!useFile && !notes.trim()) {
            return of(deck);
          }
          const generate = useFile
            ? this.api.generateCardsFromFile(deck.id, file!)
            : this.api.generateCards(deck.id, notes);
          return generate.pipe(
            map(() => deck),
            // Keep the deck even if no cards could be parsed; pass the message along.
            catchError((err: HttpErrorResponse) => {
              this.error.set(
                err.error?.file?.[0] ??
                  err.error?.notes?.[0] ??
                  $localize`Could not generate cards.`,
              );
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
        error: (err) => {
          this.saving.set(false);
          this.error.set(httpErrorMessage(err, $localize`Could not create the deck.`));
        },
      });
  }

  /** The .apkg's basic notes become the deck; description and tags are saved afterwards. */
  private importAnki(title: string, description: string, tags: string[]): void {
    const file = this.ankiFile();
    if (!file) {
      this.error.set($localize`Choose an Anki deck package (.apkg).`);
      return;
    }
    this.saving.set(true);
    this.error.set('');
    this.api
      .importAnki(file, title)
      .pipe(switchMap((deck) => this.withDetails(deck, description, tags)))
      .subscribe({
        next: (deck) => {
          this.saving.set(false);
          const skipped = deck.skipped ?? 0;
          this.router.navigate(['/decks', deck.id], {
            state: {
              warning: skipped
                ? $localize`Cards imported from Anki: ${deck.imported}:imported:. Notes skipped: ${skipped}:skipped: (not basic front-and-back cards, or with an empty or too long side).`
                : $localize`Cards imported from Anki: ${deck.imported}:imported:.`,
            },
          });
        },
        error: (err: HttpErrorResponse) => {
          this.saving.set(false);
          this.error.set(
            err.error?.file?.[0] ??
              err.error?.title?.[0] ??
              httpErrorMessage(err, $localize`Could not import the Anki deck.`),
          );
        },
      });
  }

  /** Save the description, tags and language chosen on this page on an imported deck
   * (best effort). */
  private withDetails(deck: ImportResult, description: string, tags: string[]) {
    const language = this.form.controls.language.value;
    if (!description && !tags.length && !language) return of(deck);
    return this.api.updateDeck(deck.id, { description, tags, language }).pipe(
      map(() => deck),
      catchError(() => of(deck)),
    );
  }

  /** Quizlet's export becomes the deck; description and tags are saved on it afterwards. */
  private importQuizlet(title: string, description: string, tags: string[]): void {
    const text = this.quizletText();
    if (!text.trim()) {
      this.error.set($localize`Paste the text you exported from Quizlet.`);
      return;
    }
    this.saving.set(true);
    this.error.set('');
    this.api
      .importQuizlet({
        title,
        text,
        separator: this.separator(),
        row_separator: this.rowSeparator(),
      })
      .pipe(switchMap((deck) => this.withDetails(deck, description, tags)))
      .subscribe({
        next: (deck) => {
          this.saving.set(false);
          const skipped = deck.skipped ?? 0;
          this.router.navigate(['/decks', deck.id], {
            state: {
              warning: skipped
                ? $localize`Cards imported: ${deck.imported}:imported:. Rows skipped: ${skipped}:skipped: (without both a term and a definition, or too long for a card).`
                : null,
            },
          });
        },
        error: (err: HttpErrorResponse) => {
          this.saving.set(false);
          const fields = err.error ?? {};
          this.error.set(
            fields.text?.[0] ??
              fields.separator?.[0] ??
              fields.title?.[0] ??
              httpErrorMessage(err, $localize`Could not import from Quizlet.`),
          );
        },
      });
  }
}
