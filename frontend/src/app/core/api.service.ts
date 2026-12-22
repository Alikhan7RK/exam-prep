import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';

import { environment } from '../../environments/environment';

import type { DeckStats } from '../pages/deck-detail/deck-stats';
import {
  Card,
  CardProgress,
  Deck,
  ExportFormat,
  GenerateResult,
  ImportResult,
  NewDeck,
  Page,
  Quiz,
  ReviewSession,
  SharedDeck,
  Stats,
  UndoResult,
  UserSettings,
} from './models';

export const API_URL = environment.apiUrl;

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  /**
   * One page of the user's decks (newest first), optionally only those with `tag`
   * and those matching every word of `search` (title, description or tags).
   */
  /** The user's decks for a picker: up to 100, newest first, without paging. */
  getDeckChoices(): Observable<Deck[]> {
    return this.http
      .get<Page<Deck>>(`${API_URL}/decks/`, { params: { page_size: '100' } })
      .pipe(map((page) => page.results));
  }

  getDecks(tag = '', page = 1, search = ''): Observable<Page<Deck>> {
    const params: Record<string, string> = { page: String(page) };
    if (tag) params['tag'] = tag;
    if (search.trim()) params['search'] = search.trim();
    return this.http.get<Page<Deck>>(`${API_URL}/decks/`, { params });
  }

  getDeck(id: number): Observable<Deck> {
    return this.http.get<Deck>(`${API_URL}/decks/${id}/`);
  }

  /** One deck's boxes, accuracy per day over 30 days and hardest cards. */
  getDeckStats(id: number): Observable<DeckStats> {
    return this.http.get<DeckStats>(`${API_URL}/decks/${id}/stats/`);
  }

  createDeck(deck: NewDeck): Observable<Deck> {
    return this.http.post<Deck>(`${API_URL}/decks/`, deck);
  }

  updateDeck(id: number, changes: Partial<NewDeck>): Observable<Deck> {
    return this.http.patch<Deck>(`${API_URL}/decks/${id}/`, changes);
  }

  duplicateDeck(id: number): Observable<Deck> {
    return this.http.post<Deck>(`${API_URL}/decks/${id}/duplicate/`, null);
  }

  /** Give the deck a new share link; the old one stops working. */
  regenerateShareLink(id: number): Observable<Deck> {
    return this.http.post<Deck>(`${API_URL}/decks/${id}/share/regenerate/`, null);
  }

  deleteDeck(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/decks/${id}/`);
  }

  exportDeck(id: number, format: ExportFormat): Observable<Blob> {
    return this.http.get(`${API_URL}/decks/${id}/export/`, {
      params: { format },
      responseType: 'blob',
    });
  }

  importDeck(file: File): Observable<ImportResult> {
    const body = new FormData();
    body.append('file', file);
    return this.http.post<ImportResult>(`${API_URL}/decks/import/`, body);
  }

  /** A new deck from the basic notes of an Anki .apkg; the title defaults to the file name. */
  importAnki(file: File, title = ''): Observable<ImportResult> {
    const body = new FormData();
    body.append('file', file);
    if (title) body.append('title', title);
    return this.http.post<ImportResult>(`${API_URL}/decks/import/anki/`, body);
  }

  /** A new deck from text exported by Quizlet: one card per row. */
  importQuizlet(body: {
    title: string;
    text: string;
    separator: string;
    row_separator: string;
  }): Observable<ImportResult> {
    return this.http.post<ImportResult>(`${API_URL}/decks/import/quizlet/`, body);
  }

  getSharedDeck(slug: string): Observable<SharedDeck> {
    return this.http.get<SharedDeck>(`${API_URL}/shared/${encodeURIComponent(slug)}/`);
  }

  /** Copy a shared deck into the logged-in user's decks. */
  copySharedDeck(slug: string): Observable<Deck> {
    return this.http.post<Deck>(`${API_URL}/shared/${encodeURIComponent(slug)}/copy/`, {});
  }

  getDeckCards(deckId: number): Observable<Card[]> {
    return this.http.get<Card[]>(`${API_URL}/decks/${deckId}/cards/`);
  }

  updateCard(
    id: number,
    changes: Partial<Pick<Card, 'question' | 'answer' | 'hint' | 'image_url' | 'deck'>>,
  ): Observable<Card> {
    return this.http.patch<Card>(`${API_URL}/cards/${id}/`, changes);
  }

  deleteCard(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/cards/${id}/`);
  }

  /** Delete several cards of a deck at once; ids of other decks' cards are ignored. */
  bulkDeleteCards(deckId: number, ids: number[]): Observable<{ deleted: number }> {
    return this.http.post<{ deleted: number }>(`${API_URL}/decks/${deckId}/cards/bulk-delete/`, {
      ids,
    });
  }

  generateCards(deckId: number, notes: string): Observable<GenerateResult> {
    return this.http.post<GenerateResult>(`${API_URL}/decks/${deckId}/generate/`, { notes });
  }

  generateCardsFromFile(deckId: number, file: File): Observable<GenerateResult> {
    const body = new FormData();
    body.append('file', file);
    return this.http.post<GenerateResult>(`${API_URL}/decks/${deckId}/generate/`, body);
  }

  getQuiz(deckId: number, n = 10): Observable<Quiz> {
    return this.http.get<Quiz>(`${API_URL}/decks/${deckId}/quiz/`, { params: { n } });
  }

  /**
   * Due cards in a deck; `starredOnly` limits them to the cards the user starred, and
   * `hardest` asks instead for the 10 cards missed most, due or not.
   */
  getReview(deckId: number, starredOnly = false, hardest = false): Observable<ReviewSession> {
    const params: Record<string, string> = {};
    if (hardest) params['hardest'] = 'true';
    else if (starredOnly) params['starred'] = 'true';
    return this.http.get<ReviewSession>(`${API_URL}/decks/${deckId}/review/`, { params });
  }

  /** Take back the last answer on a card; box is null when the card is new again. */
  undoAnswer(cardId: number): Observable<UndoResult> {
    return this.http.post<UndoResult>(`${API_URL}/cards/${cardId}/undo/`, null);
  }

  starCard(cardId: number, starred: boolean): Observable<{ card: number; starred: boolean }> {
    return this.http.post<{ card: number; starred: boolean }>(`${API_URL}/cards/${cardId}/star/`, {
      starred,
    });
  }

  /** Record a review answer; with an SM-2 `grade` (0–5) that is sent instead of right/wrong. */
  answerCard(cardId: number, correct: boolean, grade?: number): Observable<CardProgress> {
    const body = grade === undefined ? { correct } : { grade };
    return this.http.post<CardProgress>(`${API_URL}/cards/${cardId}/answer/`, body);
  }

  /** Add time spent reviewing (seconds since the last report) to today's total. */
  reportStudyTime(seconds: number): Observable<{ date: string; seconds: number; minutes: number }> {
    return this.http.post<{ date: string; seconds: number; minutes: number }>(
      `${API_URL}/stats/time/`,
      { seconds },
    );
  }

  getStats(): Observable<Stats> {
    return this.http.get<Stats>(`${API_URL}/stats/`);
  }

  getSettings(): Observable<UserSettings> {
    return this.http.get<UserSettings>(`${API_URL}/auth/settings/`);
  }

  updateSettings(changes: Partial<UserSettings>): Observable<UserSettings> {
    return this.http.patch<UserSettings>(`${API_URL}/auth/settings/`, changes);
  }

  /** Delete the account and all its data; the password confirms it. */
  deleteAccount(password: string): Observable<void> {
    return this.http.post<void>(`${API_URL}/auth/delete/`, { password });
  }

  changePassword(currentPassword: string, newPassword: string): Observable<void> {
    return this.http.post<void>(`${API_URL}/auth/password/`, {
      current_password: currentPassword,
      new_password: newPassword,
    });
  }
}
