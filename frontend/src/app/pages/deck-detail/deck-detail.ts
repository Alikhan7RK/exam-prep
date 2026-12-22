import { PercentPipe } from '@angular/common';
import { Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { Title } from '@angular/platform-browser';
import { Router, RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import { ApiService } from '../../core/api.service';
import { Card, Deck, DeckAccuracy, DeckLanguage, ExportFormat } from '../../core/models';
import { DECK_LANGUAGES } from '../../shared/deck-languages';
import { saveBlob, slugify } from '../../shared/download';
import { EmptyState } from '../../shared/empty-state';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { CardImage } from '../../shared/card-image';
import { ClozeText } from '../../shared/cloze-text';
import { Icon } from '../../shared/icon';
import { StarButton } from '../../shared/star-button';
import { parseTags, tagsProblem } from '../../shared/tags';
import { plural } from '../../core/i18n';
import { Loading } from '../../shared/loading';
import { DeckStats, DeckStatsPanel } from './deck-stats';

@Component({
  selector: 'app-deck-detail',
  imports: [
    ClozeText,
    RouterLink,
    ReactiveFormsModule,
    PercentPipe,
    Loading,
    ErrorMessage,
    EmptyState,
    Icon,
    StarButton,
    DeckStatsPanel,
    CardImage,
  ],
  templateUrl: './deck-detail.html',
  styleUrls: ['./deck-detail.css', './deck-detail.print.css'],
})
export class DeckDetail {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  private readonly title = inject(Title);

  /** Bound from the `:id` route parameter. */
  readonly id = input.required<string>();

  protected readonly deck = signal<Deck | null>(null);

  /** The browser tab shows the deck's name once it has loaded (and after a rename). */
  private readonly deckTitle = effect(() => {
    const deck = this.deck();
    if (deck) {
      this.title.setTitle(`${deck.title} · exam-prep`);
    }
  });
  protected readonly cards = signal<Card[]>([]);
  /** Text typed in the card search box. */
  protected readonly cardQuery = signal('');
  /** The cards matching every word of the search, in question, answer or hint. */
  protected readonly shownCards = computed(() => {
    const words = this.cardQuery().toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return this.cards();
    return this.cards().filter((card) => {
      const text = `${card.question} ${card.answer} ${card.hint}`.toLowerCase();
      return words.every((word) => text.includes(word));
    });
  });
  /** How many of the deck's cards the user starred. */
  protected readonly starredCount = computed(() => this.cards().filter((c) => c.starred).length);
  protected readonly error = signal('');
  protected readonly loading = signal(true);
  protected readonly deleting = signal(false);
  protected readonly duplicating = signal(false);
  /** Review answers for this deck; null while loading or if stats are unavailable. */
  protected readonly accuracy = signal<DeckAccuracy | null>(null);
  protected readonly deckStats = signal<DeckStats | null>(null);
  protected readonly exporting = signal<ExportFormat | null>(null);
  protected readonly savingShare = signal(false);
  protected readonly shareError = signal('');
  /** True while the "make a new link?" confirmation is showing. */
  protected readonly confirmingNewLink = signal(false);
  /** Briefly true after the share link was replaced. */
  protected readonly linkReplaced = signal(false);
  /** Briefly true after the share link was copied. */
  protected readonly linkCopied = signal(false);
  private copiedTimer: ReturnType<typeof setTimeout> | undefined;
  /** One-time message from the create-deck page (e.g. no cards could be parsed). */
  protected readonly warning = signal<string>(this.takeWarning());

  /** The card being edited, with its draft text. */
  protected readonly editingId = signal<number | null>(null);
  protected readonly editForm = new FormGroup({
    question: new FormControl('', { nonNullable: true }),
    answer: new FormControl('', { nonNullable: true }),
    hint: new FormControl('', { nonNullable: true }),
    imageUrl: new FormControl('', { nonNullable: true }),
  });
  protected readonly saving = signal(false);
  protected readonly cardError = signal('');
  /** Select mode: checkboxes on the cards and a "Delete selected" bar. */
  protected readonly selecting = signal(false);
  protected readonly selected = signal<ReadonlySet<number>>(new Set());
  protected readonly bulkDeleting = signal(false);
  protected readonly allShownSelected = computed(() => {
    const shown = this.shownCards();
    return shown.length > 0 && shown.every((c) => this.selected().has(c.id));
  });
  /** The card whose "move to deck" picker is open. */
  protected readonly movingId = signal<number | null>(null);
  /** The user's other decks a card can move to; null until first needed. */
  protected readonly moveTargets = signal<Deck[] | null>(null);
  /** The id of the deck chosen in the picker. */
  protected readonly moveTo = signal('');
  /** The card just moved away, for the confirmation line. */
  protected readonly moved = signal<{ question: string; deck: Deck } | null>(null);

  protected readonly languages = DECK_LANGUAGES;
  protected readonly savingLanguage = signal(false);
  protected readonly languageError = signal('');
  protected readonly editingTags = signal(false);
  protected readonly tagsForm = new FormGroup({
    tags: new FormControl('', { nonNullable: true }),
  });
  protected readonly savingTags = signal(false);
  protected readonly tagsError = signal('');

  constructor() {
    // Load on start and again when the route moves to another deck (e.g. its copy).
    effect(() => {
      this.id();
      untracked(() => this.load());
    });
  }

  protected load(): void {
    const deckId = Number(this.id());
    this.editingId.set(null);
    this.movingId.set(null);
    this.moveTargets.set(null);
    this.moved.set(null);
    this.selecting.set(false);
    this.selected.set(new Set());
    this.editingTags.set(false);
    this.cardError.set('');
    this.cardQuery.set('');
    this.loading.set(true);
    this.error.set('');
    forkJoin({ deck: this.api.getDeck(deckId), cards: this.api.getDeckCards(deckId) }).subscribe({
      next: ({ deck, cards }) => {
        this.deck.set(deck);
        this.cards.set(cards);
        this.loadAccuracy(deck.id);
        this.loadDeckStats(deck.id);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(httpErrorMessage(err, $localize`Could not load this deck.`));
        this.loading.set(false);
      },
    });
  }

  private loadAccuracy(deckId: number): void {
    this.accuracy.set(null);
    this.api.getStats().subscribe({
      next: (stats) => this.accuracy.set(stats.decks.find((d) => d.deck === deckId) ?? null),
      // Accuracy is a nice extra: the page works without it.
      error: () => this.accuracy.set(null),
    });
  }

  /** Boxes, 30-day accuracy and hardest cards; the page works without them. */
  private loadDeckStats(deckId: number): void {
    this.api.getDeckStats(deckId).subscribe({
      next: (stats) => this.deckStats.set(stats),
      error: () => this.deckStats.set(null),
    });
  }

  /** The public address of the deck's share page. */
  protected shareUrl(deck: Deck): string {
    return `${location.origin}/share/${deck.share_slug}`;
  }

  /** Turn the share link on or off. */
  protected setShared(deck: Deck, isPublic: boolean): void {
    this.savingShare.set(true);
    this.shareError.set('');
    this.linkCopied.set(false);
    this.confirmingNewLink.set(false);
    this.linkReplaced.set(false);
    this.api.updateDeck(deck.id, { is_public: isPublic }).subscribe({
      next: (updated) => {
        this.deck.set(updated);
        this.savingShare.set(false);
      },
      error: (err) => {
        this.shareError.set(httpErrorMessage(err, $localize`Could not change sharing.`));
        this.savingShare.set(false);
      },
    });
  }

  /** Choose whether the share page shows the owner's username. */
  protected setShowOwner(deck: Deck, show: boolean): void {
    this.savingShare.set(true);
    this.shareError.set('');
    this.api.updateDeck(deck.id, { show_owner: show }).subscribe({
      next: (updated) => {
        this.deck.set(updated);
        this.savingShare.set(false);
      },
      error: (err) => {
        this.shareError.set(httpErrorMessage(err, $localize`Could not change this setting.`));
        this.savingShare.set(false);
      },
    });
  }

  /** Replace the share link with a new one, so the old link stops working. */
  protected regenerateLink(deck: Deck): void {
    this.savingShare.set(true);
    this.shareError.set('');
    this.linkCopied.set(false);
    this.api.regenerateShareLink(deck.id).subscribe({
      next: (updated) => {
        this.deck.set(updated);
        this.savingShare.set(false);
        this.confirmingNewLink.set(false);
        this.linkReplaced.set(true);
      },
      error: (err) => {
        this.shareError.set(httpErrorMessage(err, $localize`Could not make a new link.`));
        this.savingShare.set(false);
      },
    });
  }

  protected copyShareLink(deck: Deck, field: HTMLInputElement): void {
    const done = () => {
      this.linkCopied.set(true);
      clearTimeout(this.copiedTimer);
      this.copiedTimer = setTimeout(() => this.linkCopied.set(false), 2500);
    };
    const url = this.shareUrl(deck);
    if (navigator.clipboard) {
      navigator.clipboard.writeText(url).then(done, () => this.selectLink(field));
    } else {
      this.selectLink(field);
    }
  }

  /** Without clipboard access, select the link so it can be copied by hand. */
  private selectLink(field: HTMLInputElement): void {
    field.focus();
    field.select();
    this.shareError.set(
      $localize`Could not copy automatically. The link is selected: copy it by hand.`,
    );
  }

  /** Copy the deck (cards and tags, not progress) and open the copy. */
  protected duplicateDeck(deck: Deck): void {
    this.duplicating.set(true);
    this.cardError.set('');
    this.api.duplicateDeck(deck.id).subscribe({
      next: (copy) => {
        this.duplicating.set(false);
        this.warning.set('');
        this.router.navigate(['/decks', copy.id]);
      },
      error: (err) => {
        this.duplicating.set(false);
        this.cardError.set(httpErrorMessage(err, $localize`Could not duplicate this deck.`));
      },
    });
  }

  /** Saved as soon as it is picked; it sets the voice for reading cards aloud. */
  protected saveLanguage(deck: Deck, language: DeckLanguage): void {
    this.savingLanguage.set(true);
    this.languageError.set('');
    this.api.updateDeck(deck.id, { language }).subscribe({
      next: (updated) => {
        this.deck.set(updated);
        this.savingLanguage.set(false);
      },
      error: (err) => {
        this.languageError.set(httpErrorMessage(err, $localize`Could not save the language.`));
        this.savingLanguage.set(false);
      },
    });
  }

  protected startTagEdit(deck: Deck): void {
    this.tagsForm.setValue({ tags: deck.tags.join(', ') });
    this.tagsError.set('');
    this.editingTags.set(true);
  }

  protected saveTags(deck: Deck): void {
    const tags = parseTags(this.tagsForm.getRawValue().tags);
    const problem = tagsProblem(tags);
    if (problem) {
      this.tagsError.set(problem);
      return;
    }
    this.savingTags.set(true);
    this.api.updateDeck(deck.id, { tags }).subscribe({
      next: (updated) => {
        this.deck.set(updated);
        this.editingTags.set(false);
        this.savingTags.set(false);
      },
      error: (err) => {
        this.tagsError.set(httpErrorMessage(err, $localize`Could not save the tags.`));
        this.savingTags.set(false);
      },
    });
  }

  protected setStarred(card: Card, starred: boolean): void {
    this.cards.update((cards) => cards.map((c) => (c.id === card.id ? { ...c, starred } : c)));
  }

  /** Show the deck picker for `card`, loading the user's other decks the first time. */
  protected startMove(card: Card): void {
    this.movingId.set(card.id);
    this.editingId.set(null);
    this.cardError.set('');
    this.moveTo.set(String(this.moveTargets()?.[0]?.id ?? ''));
    if (this.moveTargets() === null) {
      this.api.getDeckChoices().subscribe({
        next: (decks) => {
          const others = decks.filter((d) => d.id !== card.deck);
          this.moveTargets.set(others);
          this.moveTo.set(String(others[0]?.id ?? ''));
        },
        error: (err) => {
          this.movingId.set(null);
          this.cardError.set(httpErrorMessage(err, $localize`Could not load your decks.`));
        },
      });
    }
  }

  protected moveCard(card: Card, deckId: string): void {
    const target = this.moveTargets()?.find((d) => d.id === Number(deckId));
    if (!target) return;
    this.saving.set(true);
    this.api.updateCard(card.id, { deck: target.id }).subscribe({
      next: () => {
        this.saving.set(false);
        this.movingId.set(null);
        this.cards.update((cards) => cards.filter((c) => c.id !== card.id));
        this.moved.set({ question: card.question, deck: target });
        this.refreshCounts(card.deck);
      },
      error: (err) => {
        this.saving.set(false);
        this.cardError.set(httpErrorMessage(err, $localize`Could not move the card.`));
      },
    });
  }

  protected startEdit(card: Card): void {
    this.movingId.set(null);
    this.editingId.set(card.id);
    this.editForm.setValue({
      question: card.question,
      answer: card.answer,
      hint: card.hint,
      imageUrl: card.image_url ?? '',
    });
    this.cardError.set('');
  }

  protected cancelEdit(): void {
    this.editingId.set(null);
    this.cardError.set('');
  }

  protected saveEdit(card: Card): void {
    const question = this.editForm.controls.question.value.trim();
    const answer = this.editForm.controls.answer.value.trim();
    const hint = this.editForm.controls.hint.value.trim();
    const image_url = this.editForm.controls.imageUrl.value.trim();
    if (!question || !answer) {
      this.cardError.set($localize`Question and answer cannot be empty.`);
      return;
    }
    if (question.length > 500 || answer.length > 2000 || hint.length > 300) {
      this.cardError.set(
        $localize`Too long: questions can have 500 characters, answers 2000, hints 300.`,
      );
      return;
    }
    if (image_url && !/^https:\/\/\S+$/i.test(image_url)) {
      this.cardError.set($localize`Use an https:// address for the image.`);
      return;
    }
    this.saving.set(true);
    this.api.updateCard(card.id, { question, answer, hint, image_url }).subscribe({
      next: (updated) => {
        this.cards.update((cards) => cards.map((c) => (c.id === updated.id ? updated : c)));
        this.saving.set(false);
        this.editingId.set(null);
        this.refreshCounts(card.deck);
      },
      error: (err) => {
        this.saving.set(false);
        this.cardError.set(
          err.error?.image_url?.[0] ?? httpErrorMessage(err, $localize`Could not save the card.`),
        );
      },
    });
  }

  protected selectLabel(card: Card): string {
    return $localize`Select card: ${card.question}:question:`;
  }

  protected toggleSelecting(): void {
    this.selecting.update((on) => !on);
    this.selected.set(new Set());
    this.editingId.set(null);
    this.cardError.set('');
  }

  protected toggleSelected(card: Card, on: boolean): void {
    this.selected.update((ids) => {
      const next = new Set(ids);
      if (on) next.add(card.id);
      else next.delete(card.id);
      return next;
    });
  }

  /** Select every card the search shows, or clear the selection when all are selected. */
  protected toggleAllShown(): void {
    const shown = this.shownCards().map((c) => c.id);
    const all = shown.every((id) => this.selected().has(id));
    this.selected.set(all ? new Set() : new Set(shown));
  }

  protected deleteSelected(deckId: number): void {
    const ids = [...this.selected()];
    if (!ids.length) return;
    if (
      !confirm(
        plural(ids.length, {
          one: $localize`:@@bulkDelete.confirm.one:Delete ${ids.length}:count: card? This cannot be undone.`,
          few: $localize`:@@bulkDelete.confirm.few:Delete ${ids.length}:count: cards? This cannot be undone.`,
          many: $localize`:@@bulkDelete.confirm.many:Delete ${ids.length}:count: cards? This cannot be undone.`,
          other: $localize`:@@bulkDelete.confirm.other:Delete ${ids.length}:count: cards? This cannot be undone.`,
        }),
      )
    ) {
      return;
    }
    this.bulkDeleting.set(true);
    this.api.bulkDeleteCards(deckId, ids).subscribe({
      next: () => {
        const gone = new Set(ids);
        this.cards.update((cards) => cards.filter((c) => !gone.has(c.id)));
        this.bulkDeleting.set(false);
        this.selecting.set(false);
        this.selected.set(new Set());
        this.refreshCounts(deckId);
      },
      error: (err) => {
        this.bulkDeleting.set(false);
        this.cardError.set(httpErrorMessage(err, $localize`Could not delete the selected cards.`));
      },
    });
  }

  protected deleteCard(card: Card): void {
    if (!confirm($localize`Delete the card “${card.question}:question:”?`)) {
      return;
    }
    this.api.deleteCard(card.id).subscribe({
      next: () => {
        this.cards.update((cards) => cards.filter((c) => c.id !== card.id));
        this.refreshCounts(card.deck);
      },
      error: (err) =>
        this.cardError.set(httpErrorMessage(err, $localize`Could not delete the card.`)),
    });
  }

  /** Reload the deck so its due and card counts match the cards after a change. */
  private refreshCounts(deckId: number): void {
    this.api.getDeck(deckId).subscribe({
      next: (deck) => this.deck.set(deck),
      // The counts stay as they were; the next page load corrects them.
      error: () => undefined,
    });
    this.loadDeckStats(deckId);
  }

  protected exportDeck(deck: Deck, format: ExportFormat): void {
    this.exporting.set(format);
    this.cardError.set('');
    this.api.exportDeck(deck.id, format).subscribe({
      next: (blob) => {
        saveBlob(blob, `${slugify(deck.title)}.${format}`);
        this.exporting.set(null);
      },
      error: (err) => {
        this.exporting.set(null);
        this.cardError.set(httpErrorMessage(err, $localize`Could not export the deck.`));
      },
    });
  }

  protected deleteDeck(deck: Deck): void {
    if (confirm($localize`Delete “${deck.title}:title:” and all its cards?`)) {
      this.deleting.set(true);
      this.api.deleteDeck(deck.id).subscribe({
        next: () => this.router.navigate(['/decks']),
        error: (err) => {
          this.deleting.set(false);
          this.cardError.set(httpErrorMessage(err, $localize`Could not delete the deck.`));
        },
      });
    }
  }

  /**
   * Read the warning passed in the navigation state, then remove it so it does
   * not come back on reload or when navigating back to this page.
   */
  private takeWarning(): string {
    const state = history.state ?? {};
    const warning = typeof state.warning === 'string' ? state.warning : '';
    if (warning) {
      history.replaceState({ ...state, warning: null }, '');
    }
    return warning;
  }
}
