import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { API_URL, ApiService } from './api.service';

describe('ApiService', () => {
  let api: ApiService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    api = TestBed.inject(ApiService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('gets the first page of decks by default', () => {
    let count = -1;
    api.getDecks().subscribe((page) => (count = page.count));
    const req = http.expectOne((r) => r.url === `${API_URL}/decks/`);
    expect(req.request.params.get('page')).toBe('1');
    expect(req.request.params.has('tag')).toBe(false);
    req.flush({ count: 0, next: null, previous: null, results: [] });
    expect(count).toBe(0);
  });

  it('passes the tag and page number', () => {
    api.getDecks('biology', 3).subscribe();
    const req = http.expectOne((r) => r.url === `${API_URL}/decks/`);
    expect(req.request.params.get('tag')).toBe('biology');
    expect(req.request.params.get('page')).toBe('3');
    req.flush({ count: 0, next: null, previous: null, results: [] });
  });

  it('creates, updates, duplicates and deletes decks', () => {
    api.createDeck({ title: 'Bio', tags: ['science'] }).subscribe();
    const create = http.expectOne(`${API_URL}/decks/`);
    expect(create.request.method).toBe('POST');
    expect(create.request.body).toEqual({ title: 'Bio', tags: ['science'] });
    create.flush({});

    api.updateDeck(4, { tags: [] }).subscribe();
    const update = http.expectOne(`${API_URL}/decks/4/`);
    expect(update.request.method).toBe('PATCH');
    expect(update.request.body).toEqual({ tags: [] });
    update.flush({});

    api.duplicateDeck(4).subscribe();
    expect(http.expectOne(`${API_URL}/decks/4/duplicate/`).request.method).toBe('POST');

    api.deleteDeck(4).subscribe();
    expect(http.expectOne(`${API_URL}/decks/4/`).request.method).toBe('DELETE');
  });

  it('generates cards from notes as JSON and from a file as form data', () => {
    api.generateCards(2, 'A - b').subscribe();
    const fromNotes = http.expectOne(`${API_URL}/decks/2/generate/`);
    expect(fromNotes.request.body).toEqual({ notes: 'A - b' });
    fromNotes.flush({});

    const file = new File(['A - b'], 'notes.txt', { type: 'text/plain' });
    api.generateCardsFromFile(2, file).subscribe();
    const fromFile = http.expectOne(`${API_URL}/decks/2/generate/`);
    expect(fromFile.request.body).toBeInstanceOf(FormData);
    expect((fromFile.request.body as FormData).get('file')).toBe(file);
    fromFile.flush({});
  });

  it('exports a deck as a blob in the chosen format', () => {
    api.exportDeck(7, 'csv').subscribe();
    const req = http.expectOne((r) => r.url === `${API_URL}/decks/7/export/`);
    expect(req.request.params.get('format')).toBe('csv');
    expect(req.request.responseType).toBe('blob');
    req.flush(new Blob(['question,answer']));
  });

  it('imports a deck file as form data', () => {
    const file = new File(['{}'], 'deck.json', { type: 'application/json' });
    api.importDeck(file).subscribe();
    const req = http.expectOne(`${API_URL}/decks/import/`);
    expect((req.request.body as FormData).get('file')).toBe(file);
    req.flush({});
  });

  it('asks for a quiz with the number of questions', () => {
    api.getQuiz(3, 5).subscribe();
    const req = http.expectOne((r) => r.url === `${API_URL}/decks/3/quiz/`);
    expect(req.request.params.get('n')).toBe('5');
    req.flush({});
  });

  it('loads the review session and records answers', () => {
    api.getReview(3).subscribe();
    http.expectOne(`${API_URL}/decks/3/review/`).flush({ deck: 3, due_count: 0, cards: [] });

    api.answerCard(11, false).subscribe();
    const answer = http.expectOne(`${API_URL}/cards/11/answer/`);
    expect(answer.request.method).toBe('POST');
    expect(answer.request.body).toEqual({ correct: false });
    answer.flush({ card: 11, box: 1, next_review: '2026-12-18' });
  });

  it('asks for starred or hardest cards in the review session', () => {
    api.getReview(3, true).subscribe();
    let req = http.expectOne((r) => r.url === `${API_URL}/decks/3/review/`);
    expect(req.request.params.get('starred')).toBe('true');
    req.flush({ deck: 3, due_count: 0, cards: [] });

    api.getReview(3, false, true).subscribe();
    req = http.expectOne((r) => r.url === `${API_URL}/decks/3/review/`);
    expect(req.request.params.get('hardest')).toBe('true');
    expect(req.request.params.has('starred')).toBe(false);
    req.flush({ deck: 3, due_count: 0, cards: [] });
  });

  it('updates and deletes cards', () => {
    api.updateCard(9, { hint: 'h' }).subscribe();
    const update = http.expectOne(`${API_URL}/cards/9/`);
    expect(update.request.method).toBe('PATCH');
    expect(update.request.body).toEqual({ hint: 'h' });
    update.flush({});

    api.deleteCard(9).subscribe();
    expect(http.expectOne(`${API_URL}/cards/9/`).request.method).toBe('DELETE');
  });
});
