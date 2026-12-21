import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { QuizQuestion } from '../../core/models';
import { ErrorMessage } from '../../shared/error-message';
import { CardImage } from '../../shared/card-image';
import { Flashcard } from '../../shared/flashcard';
import { httpErrorMessage } from '../../shared/http-error';
import { ClozeText } from '../../shared/cloze-text';
import { Icon } from '../../shared/icon';
import { Loading } from '../../shared/loading';

@Component({
  selector: 'app-quiz',
  imports: [ClozeText, RouterLink, Loading, ErrorMessage, Flashcard, Icon, CardImage],
  templateUrl: './quiz.html',
  styleUrl: './quiz.css',
})
export class Quiz implements OnInit {
  protected readonly Math = Math;
  private readonly api = inject(ApiService);

  /** Bound from the `:id` route parameter. */
  readonly id = input.required<string>();

  protected readonly questions = signal<QuizQuestion[]>([]);
  protected readonly index = signal(0);
  protected readonly selected = signal<string | null>(null);
  protected readonly score = signal(0);
  protected readonly finished = signal(false);
  protected readonly loading = signal(true);
  protected readonly error = signal('');
  protected readonly current = computed(() => this.questions()[this.index()]);
  protected readonly isLast = computed(() => this.index() === this.questions().length - 1);

  ngOnInit(): void {
    this.start();
  }

  protected start(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getQuiz(Number(this.id()), 10).subscribe({
      next: (quiz) => {
        this.questions.set(quiz.questions);
        this.index.set(0);
        this.selected.set(null);
        this.score.set(0);
        this.finished.set(false);
        this.loading.set(false);
      },
      error: (err: HttpErrorResponse) => {
        this.error.set(httpErrorMessage(err, $localize`Could not load the quiz.`));
        this.loading.set(false);
      },
    });
  }

  protected choose(option: string): void {
    if (this.selected() !== null) return;
    this.selected.set(option);
    if (option === this.current().answer) {
      this.score.update((s) => s + 1);
    }
  }

  protected next(): void {
    if (this.isLast()) {
      this.finished.set(true);
    } else {
      this.index.update((i) => i + 1);
      this.selected.set(null);
    }
  }

  protected optionClass(option: string): string {
    const selected = this.selected();
    if (selected === null) return '';
    if (option === this.current().answer) return 'correct';
    return option === selected ? 'wrong' : '';
  }
}
