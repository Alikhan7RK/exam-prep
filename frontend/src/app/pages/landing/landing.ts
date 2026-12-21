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
    $localize`Paste your lecture notes or upload a .txt, .md or .pdf file.`,
    $localize`Every “Term – definition” or Q/A pair becomes a flashcard.`,
    $localize`Study, review the cards that are due and quiz yourself before the exam.`,
  ];

  protected readonly features: Feature[] = [
    {
      icon: 'notes',
      title: $localize`Cards from your notes`,
      text: $localize`A simple rule-based parser turns plain text into flashcards. No AI, no API keys.`,
    },
    {
      icon: 'repeat',
      title: $localize`Spaced repetition`,
      text: $localize`Leitner boxes bring back the cards you miss and space out the ones you know.`,
    },
    {
      icon: 'quiz',
      title: $localize`Multiple-choice quizzes`,
      text: $localize`Test yourself with quizzes built from the answers in your own deck.`,
    },
    {
      icon: 'chart',
      title: $localize`Progress dashboard`,
      text: $localize`Daily goal, study streak, an activity heatmap and cards per box.`,
    },
    {
      icon: 'tag',
      title: $localize`Tags and search`,
      text: $localize`Tag decks by subject or exam and find any deck in a second.`,
    },
    {
      icon: 'box',
      title: $localize`Export and import`,
      text: $localize`Download a deck as JSON or CSV and bring it back whenever you like.`,
    },
  ];
}
