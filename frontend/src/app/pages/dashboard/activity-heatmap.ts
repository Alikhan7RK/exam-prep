import { DatePipe, formatDate } from '@angular/common';
import { Component, computed, input } from '@angular/core';

import { activeLanguage, plural } from '../../core/i18n';
import { ActivityDay } from '../../core/models';

/** Lower bounds of the colour levels 1–4 (0 means no reviews that day). */
export const LEVEL_THRESHOLDS = [1, 5, 10, 20];

export function activityLevel(reviewed: number): number {
  return LEVEL_THRESHOLDS.filter((min) => reviewed >= min).length;
}

interface Cell extends ActivityDay {
  level: number;
  row: number;
  column: number;
  label: string;
}

/**
 * Short weekday names, Monday first, in the UI language (5 Jan 2026 was a Monday). They come
 * from Angular's locale data, like the month names, not from the browser's Intl, which may
 * have no Russian or Kazakh names.
 */
export function weekdayNames(language: string = activeLanguage()): string[] {
  return Array.from({ length: 7 }, (_, i) => formatDate(new Date(2026, 0, 5 + i), 'EEE', language));
}

/** A month-style calendar of review activity: one column per weekday, one row per week. */
@Component({
  selector: 'app-activity-heatmap',
  imports: [DatePipe],
  template: `
    <div class="heatmap" role="img" [attr.aria-label]="summary()">
      @for (day of weekdays; track day; let i = $index) {
        <span class="weekday" [style.grid-column]="i + 1" aria-hidden="true">{{ day }}</span>
      }
      @for (cell of cells(); track cell.date) {
        <span
          class="cell"
          [attr.data-level]="cell.level"
          [style.grid-row]="cell.row"
          [style.grid-column]="cell.column"
          [title]="cell.label"
        ></span>
      }
    </div>
    <div class="footer">
      @if (cells().length) {
        <span>
          {{ cells()[0].date | date: 'MMM d' }} –
          {{ cells()[cells().length - 1].date | date: 'MMM d' }}
        </span>
      }
      <span class="legend" aria-hidden="true">
        <ng-container i18n>Less</ng-container>
        @for (level of [0, 1, 2, 3, 4]; track level) {
          <span class="cell" [attr.data-level]="level"></span>
        }
        <ng-container i18n>More</ng-container>
      </span>
    </div>
  `,
  styles: `
    :host {
      display: block;
    }
    .heatmap {
      display: grid;
      grid-template-columns: repeat(7, minmax(0, 1fr));
      gap: 5px;
      max-width: 22rem;
      padding: 2px;
    }
    .weekday {
      grid-row: 1;
      font-size: var(--text-xs);
      font-weight: 600;
      text-align: center;
      color: var(--muted);
    }
    .cell {
      display: inline-block;
      border-radius: var(--radius-sm);
      background: var(--heat-0);
    }
    .heatmap .cell {
      aspect-ratio: 1;
    }
    .legend .cell {
      width: 12px;
      height: 12px;
      border-radius: 3px;
    }
    .cell[data-level='1'] {
      background: var(--heat-1);
    }
    .cell[data-level='2'] {
      background: var(--heat-2);
    }
    .cell[data-level='3'] {
      background: var(--heat-3);
    }
    .cell[data-level='4'] {
      background: var(--heat-4);
    }
    .heatmap .cell:hover {
      outline: 2px solid var(--text);
      outline-offset: 1px;
    }
    .footer {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 0.5rem;
      max-width: 22rem;
      margin-top: var(--space-3);
      font-size: var(--text-xs);
      color: var(--muted);
    }
    .legend {
      display: inline-flex;
      align-items: center;
      gap: 3px;
    }
  `,
})
export class ActivityHeatmap {
  /** Days in order, oldest first (as returned by /api/stats/). */
  readonly days = input.required<ActivityDay[]>();

  protected readonly weekdays = weekdayNames();

  protected readonly cells = computed<Cell[]>(() => {
    const days = this.days();
    if (!days.length) return [];
    const firstWeekday = weekday(days[0].date);
    return days.map((day, offset) => {
      const position = firstWeekday + offset;
      return {
        ...day,
        level: activityLevel(day.reviewed),
        // Row 1 holds the weekday labels.
        row: Math.floor(position / 7) + 2,
        column: (position % 7) + 1,
        label: `${formatDay(day.date)}: ${dayLabel(day)}`,
      };
    });
  });

  protected readonly summary = computed(() => {
    const days = this.days();
    const active = days.filter((d) => d.reviewed > 0);
    const total = active.reduce((sum, d) => sum + d.reviewed, 0);
    const reviewed = plural(total, {
      one: $localize`:@@heatmap.summary.one:Review activity: ${total}:count: card reviewed`,
      few: $localize`:@@heatmap.summary.few:Review activity: ${total}:count: cards reviewed`,
      many: $localize`:@@heatmap.summary.many:Review activity: ${total}:count: cards reviewed`,
      other: $localize`:@@heatmap.summary.other:Review activity: ${total}:count: cards reviewed`,
    });
    return $localize`${reviewed}:reviewed: on ${active.length}:active: of the last ${days.length}:days: days.`;
  });
}

/** Monday = 0 … Sunday = 6, for a YYYY-MM-DD date. */
function weekday(date: string): number {
  return (parseDay(date).getDay() + 6) % 7;
}

function parseDay(date: string): Date {
  const [y, m, d] = date.split('-').map(Number);
  return new Date(y, m - 1, d);
}

function dayLabel(day: ActivityDay): string {
  if (day.reviewed === 0) return $localize`no reviews`;
  const reviewed = plural(day.reviewed, {
    one: $localize`:@@heatmap.day.one:${day.reviewed}:count: card reviewed`,
    few: $localize`:@@heatmap.day.few:${day.reviewed}:count: cards reviewed`,
    many: $localize`:@@heatmap.day.many:${day.reviewed}:count: cards reviewed`,
    other: $localize`:@@heatmap.day.other:${day.reviewed}:count: cards reviewed`,
  });
  return $localize`${reviewed}:reviewed:, ${day.correct}:correct: correct`;
}

function formatDay(date: string): string {
  return parseDay(date).toLocaleDateString(activeLanguage(), {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
  });
}
