import type { Language } from './i18n';

export interface Deck {
  id: number;
  title: string;
  description: string;
  /** Lowercase tag names, sorted. */
  tags: string[];
  /** The language of the cards, for reading them aloud; '' when not set. */
  language?: DeckLanguage;
  created_at: string;
  card_count: number;
  /** Cards due for review today, in the user's own time zone. */
  due_count: number;
  /** Anyone with the share link (/share/<share_slug>) can view and copy the deck. */
  is_public: boolean;
  /** The share page shows the owner's username (off by default). */
  show_owner: boolean;
  share_slug: string;
}

/** One page of a paginated list (Django REST framework page-number pagination). */
export interface Page<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export type ExportFormat = 'json' | 'csv';

export interface ImportResult extends Deck {
  imported: number;
  /** Rows or notes left out (Quizlet and Anki imports): incomplete or too long. */
  skipped?: number;
}

/** A deck someone shared, as anyone with its link sees it (GET /api/shared/<slug>/). */
export interface SharedDeck {
  slug: string;
  title: string;
  description: string;
  tags: string[];
  /** Username of the person who shared it, or null unless they chose to show it. */
  owner: string | null;
  created_at: string;
  card_count: number;
  cards: { question: string; answer: string; hint: string }[];
}

export type DeckLanguage = '' | 'en' | 'ru' | 'kk' | 'other';

export interface NewDeck {
  title: string;
  description?: string;
  tags?: string[];
  language?: DeckLanguage;
  is_public?: boolean;
  show_owner?: boolean;
}

export interface Card {
  id: number;
  deck: number;
  question: string;
  answer: string;
  /** Optional hint shown on request while studying; empty when not set. */
  hint: string;
  /** Optional https picture shown with the question; empty when not set. */
  image_url?: string;
  /** The user starred the card (stars are personal). */
  starred?: boolean;
}

export interface GenerateResult {
  created: number;
  cards: Card[];
}

export interface QuizQuestion {
  card_id: number;
  question: string;
  /** The card's picture, or empty. */
  image_url?: string;
  options: string[];
  answer: string;
}

export interface Quiz {
  deck: number;
  questions: QuizQuestion[];
}

export interface ReviewCard extends Card {
  /** Current Leitner box (1–5), or null for a card never reviewed. */
  box: number | null;
  next_review: string | null;
}

export interface ReviewSession {
  deck: number;
  due_count: number;
  cards: ReviewCard[];
}

export interface CardProgress {
  card: number;
  box: number;
  next_review: string;
  /** SM-2 state, kept in both modes. */
  ease_factor?: number;
  interval?: number;
  repetitions?: number;
}

/** Progress after an undone answer; box and next_review are null when the card is new again. */
export interface UndoResult {
  card: number;
  box: number | null;
  next_review: string | null;
}

export interface Stats {
  total_decks: number;
  total_cards: number;
  due_today: number;
  /** Cards not due today that come due tomorrow. */
  due_tomorrow: number;
  /** Cards not due today that come due in the next 7 days (tomorrow included). */
  due_this_week: number;
  new_cards: number;
  /** Cards per Leitner box, keyed "1".."5". */
  cards_per_box: Record<string, number>;
  /** Days in a row with at least one review, counting today (or yesterday if not yet today). */
  current_streak: number;
  longest_streak: number;
  /** Review answers given today. */
  reviewed_today: number;
  /** Whole minutes spent reviewing today. */
  minutes_today?: number;
  /** Cards the user wants to review per day. */
  daily_goal: number;
  /** Review answers per day for the last 30 days, oldest first. */
  activity: ActivityDay[];
  /** Review answers per deck, newest deck first. */
  decks: DeckAccuracy[];
  /** The last 7 days (today included) against the 7 days before. */
  week: WeekSummary;
}

export interface WeekSummary {
  /** First day of this week (YYYY-MM-DD): 6 days before today. */
  start: string;
  reviewed: number;
  correct: number;
  last_week_reviewed: number;
  last_week_correct: number;
  /** reviewed - last_week_reviewed */
  change: number;
}

export interface UserSettings {
  /** Cards the user wants to review per day (1–500). */
  daily_goal: number;
  /** IANA time zone in which the user's study days start; '' means UTC. */
  timezone: string;
  /** UI language saved on the account; '' until the user has one. */
  language: Language | '';
  /** How review dates are worked out: Leitner boxes (the default) or SM-2. */
  algorithm: ReviewAlgorithm;
}

export type ReviewAlgorithm = 'leitner' | 'sm2';

export interface ActivityDay {
  /** YYYY-MM-DD */
  date: string;
  reviewed: number;
  correct: number;
}

export interface DeckAccuracy {
  deck: number;
  title: string;
  correct: number;
  wrong: number;
  /** Share of correct answers (0–1), or null before the first answer. */
  accuracy: number | null;
}
