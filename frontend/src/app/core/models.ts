export interface Deck {
  id: number;
  title: string;
  description: string;
  created_at: string;
  card_count: number;
}

export interface NewDeck {
  title: string;
  description?: string;
}

export interface Card {
  id: number;
  deck: number;
  question: string;
  answer: string;
}

export interface GenerateResult {
  created: number;
  cards: Card[];
}

export interface QuizQuestion {
  card_id: number;
  question: string;
  options: string[];
  answer: string;
}

export interface Quiz {
  deck: number;
  questions: QuizQuestion[];
}
