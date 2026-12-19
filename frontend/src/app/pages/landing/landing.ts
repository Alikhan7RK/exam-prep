import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Icon, IconName } from '../../shared/icon';

interface Feature {
  icon: IconName;
  title: string;
  text: string;
}

/** The public home page: what the app does, with links to register and log in. */
@Component({
  selector: 'app-landing',
  imports: [RouterLink, Icon],
  templateUrl: './landing.html',
  styleUrl: './landing.css',
})
export class Landing {
  protected readonly steps = [
    'Paste your lecture notes or upload a .txt, .md or .pdf file.',
    'Every “Term – definition” or Q/A pair becomes a flashcard.',
    'Study, review the cards that are due and quiz yourself before the exam.',
  ];

  protected readonly features: Feature[] = [
    {
      icon: 'notes',
      title: 'Cards from your notes',
      text: 'A simple rule-based parser turns plain text into flashcards. No AI, no API keys.',
    },
    {
      icon: 'repeat',
      title: 'Spaced repetition',
      text: 'Leitner boxes bring back the cards you miss and space out the ones you know.',
    },
    {
      icon: 'quiz',
      title: 'Multiple-choice quizzes',
      text: 'Test yourself with quizzes built from the answers in your own deck.',
    },
    {
      icon: 'chart',
      title: 'Progress dashboard',
      text: 'Daily goal, study streak, an activity heatmap and cards per box.',
    },
    {
      icon: 'tag',
      title: 'Tags and search',
      text: 'Tag decks by subject or exam and find any deck in a second.',
    },
    {
      icon: 'box',
      title: 'Export and import',
      text: 'Download a deck as JSON or CSV and bring it back whenever you like.',
    },
  ];
}
