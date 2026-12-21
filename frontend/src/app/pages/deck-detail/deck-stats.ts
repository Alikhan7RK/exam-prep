import { DatePipe, PercentPipe } from '@angular/common';
import { Component, computed, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ClozeText } from '../../shared/cloze-text';

/** GET /api/decks/<id>/stats/ */
export interface DeckStats {
  deck: number;
  total_cards: number;
  /** Cards never reviewed, so in no box yet. */
  new_cards: number;
  /** Reviewed cards per Leitner box, "1" to "5". */
  boxes: Record<string, number>;
  reviewed_30d: number;
  accuracy_30d: number | null;
  /** The last 30 days, oldest first. */
  accuracy: { date: string; reviewed: number; correct: number; accuracy: number | null }[];
  /** Up to 10 most-missed cards, hardest first. */
  hardest: HardCard[];
}

export interface HardCard {
  id: number;
  question: string;
  answer: string;
  box: number;
  correct_count: number;
  wrong_count: number;
}

/** The accuracy chart's drawing area, in SVG units. */
const WIDTH = 320;
const HEIGHT = 120;
const TOP = 8;
const BOTTOM = 8;

/**
 * A deck's progress: its cards per Leitner box, review accuracy per day over the last
 * 30 days, and the five cards missed most.
 */
@Component({
  selector: 'app-deck-stats',
  imports: [ClozeText, DatePipe, PercentPipe, RouterLink],
  template: `
    <section class="deck-stats" aria-labelledby="deck-stats-heading">
      <h2 id="deck-stats-heading" i18n>Progress in this deck</h2>
      <div class="grid">
        <div class="panel">
          <h3 i18n>Cards per box</h3>
          <div class="box-bar" role="img" [attr.aria-label]="boxSummary()">
            @for (part of boxParts(); track part.key) {
              @if (part.count) {
                <span
                  class="segment {{ part.key }}"
                  [style.flex-grow]="part.count"
                  [title]="part.label + ': ' + part.count"
                ></span>
              }
            }
          </div>
          <ul class="legend" aria-hidden="true">
            @for (part of boxParts(); track part.key) {
              <li>
                <span class="swatch {{ part.key }}"></span>{{ part.label }}
                <strong>{{ part.count }}</strong>
              </li>
            }
          </ul>
        </div>

        <div class="panel">
          <h3 i18n>Accuracy, last 30 days</h3>
          @if (stats().accuracy_30d !== null) {
            <p class="figure">
              <strong>{{ stats().accuracy_30d | percent }}</strong>
              <span i18n>{stats().reviewed_30d, plural,
                =1 {of 1 answer}
                other {of {{ stats().reviewed_30d }} answers}
              }</span>
            </p>
            <div class="chart" (mouseleave)="hovered.set(null)">
              <svg
                [attr.viewBox]="'0 0 ' + width + ' ' + height"
                role="img"
                [attr.aria-label]="chartSummary()"
              >
                @for (level of [1, 0.5, 0]; track level) {
                  <line
                    class="grid-line"
                    x1="0"
                    [attr.x2]="width"
                    [attr.y1]="y(level)"
                    [attr.y2]="y(level)"
                  />
                }
                @for (path of linePaths(); track $index) {
                  <path class="line" [attr.d]="path" />
                }
                @if (hovered(); as day) {
                  <line
                    class="crosshair"
                    [attr.x1]="day.x"
                    [attr.x2]="day.x"
                    [attr.y1]="0"
                    [attr.y2]="height"
                  />
                }
                @for (point of points(); track point.date) {
                  @if (point.accuracy !== null) {
                    <circle class="dot" [attr.cx]="point.x" [attr.cy]="point.y" r="4" />
                  }
                }
                @for (point of points(); track point.date) {
                  <rect
                    class="hit"
                    [attr.x]="point.x - step() / 2"
                    y="0"
                    [attr.width]="step()"
                    [attr.height]="height"
                    (mouseenter)="hovered.set(point)"
                  />
                }
              </svg>
              <div class="axis" aria-hidden="true">
                <span>{{ stats().accuracy[0].date | date: 'MMM d' }}</span>
                <span>{{
                  stats().accuracy[stats().accuracy.length - 1].date | date: 'MMM d'
                }}</span>
              </div>
              @if (hovered(); as day) {
                <p class="tooltip" [style.left.%]="(day.x / width) * 100">
                  <span>{{ day.date | date: 'MMM d' }}</span>
                  @if (day.accuracy !== null) {
                    <strong>{{ day.accuracy | percent }}</strong>
                    <span i18n>{{ day.correct }} of {{ day.reviewed }} right</span>
                  } @else {
                    <span i18n>No reviews</span>
                  }
                </p>
              }
            </div>
            <table class="visually-hidden">
              <caption i18n>
                Review accuracy per day
              </caption>
              <tr>
                <th scope="col" i18n>Day</th>
                <th scope="col" i18n>Right</th>
                <th scope="col" i18n>Answers</th>
              </tr>
              @for (day of reviewedDays(); track day.date) {
                <tr>
                  <td>{{ day.date | date: 'mediumDate' }}</td>
                  <td>{{ day.correct }}</td>
                  <td>{{ day.reviewed }}</td>
                </tr>
              }
            </table>
          } @else {
            <p class="muted" i18n>No reviews in the last 30 days.</p>
          }
        </div>

        <div class="panel hardest">
          <h3 i18n>Hardest cards</h3>
          @if (topHardest().length) {
            <ol>
              @for (card of topHardest(); track card.id) {
                <li>
                  <span class="question"><app-cloze-text [text]="card.question" /></span>
                  <span class="missed" i18n
                    >missed {{ card.wrong_count }} of
                    {{ card.wrong_count + card.correct_count }}</span
                  >
                </li>
              }
            </ol>
            <a
              class="button secondary small"
              [routerLink]="['/decks', stats().deck, 'review']"
              [queryParams]="{ hardest: 1 }"
              i18n
              >Practice hardest cards</a
            >
          } @else {
            <p class="muted" i18n>
              No missed cards yet. Cards you get wrong in reviews show up here.
            </p>
          }
        </div>
      </div>
    </section>
  `,
  styleUrl: './deck-stats.css',
})
export class DeckStatsPanel {
  readonly stats = input.required<DeckStats>();

  protected readonly width = WIDTH;
  protected readonly height = HEIGHT;
  protected readonly hovered = signal<ChartPoint | null>(null);

  protected readonly boxParts = computed(() => {
    const stats = this.stats();
    return [
      { key: 'new', label: $localize`New`, count: stats.new_cards },
      ...[1, 2, 3, 4, 5].map((box) => ({
        key: `box-${box}`,
        label: $localize`Box ${box}:box:`,
        count: stats.boxes[String(box)] ?? 0,
      })),
    ];
  });

  protected readonly boxSummary = computed(() =>
    this.boxParts()
      .map((part) => `${part.label}: ${part.count}`)
      .join(', '),
  );

  protected readonly step = computed(() => WIDTH / this.stats().accuracy.length);

  protected readonly points = computed<ChartPoint[]>(() =>
    this.stats().accuracy.map((day, i) => ({
      ...day,
      x: this.step() * (i + 0.5),
      y: day.accuracy === null ? null : this.y(day.accuracy),
    })),
  );

  /** One path per run of consecutive days with reviews; days without any leave a gap. */
  protected readonly linePaths = computed(() => {
    const paths: string[] = [];
    let current = '';
    for (const point of this.points()) {
      if (point.y === null) {
        if (current) paths.push(current);
        current = '';
        continue;
      }
      current += `${current ? 'L' : 'M'}${point.x.toFixed(1)},${point.y.toFixed(1)}`;
    }
    if (current) paths.push(current);
    return paths;
  });

  protected readonly reviewedDays = computed(() =>
    this.stats().accuracy.filter((day) => day.reviewed > 0),
  );

  protected readonly chartSummary = computed(() => {
    const days = this.reviewedDays().length;
    return $localize`Accuracy per day: answers on ${days}:days: of the last 30 days.`;
  });

  protected readonly topHardest = computed(() => this.stats().hardest.slice(0, 5));

  protected y(accuracy: number): number {
    return TOP + (1 - accuracy) * (HEIGHT - TOP - BOTTOM);
  }
}

type ChartPoint = DeckStats['accuracy'][number] & { x: number; y: number | null };
