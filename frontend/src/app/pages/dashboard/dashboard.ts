import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { Stats } from '../../core/models';
import { EmptyState } from '../../shared/empty-state';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { Icon } from '../../shared/icon';
import { Loading } from '../../shared/loading';
import { ActivityHeatmap } from './activity-heatmap';

const INTERVAL_DAYS: Record<number, number> = { 1: 1, 2: 2, 3: 4, 4: 7, 5: 14 };

@Component({
  selector: 'app-dashboard',
  imports: [RouterLink, Loading, ErrorMessage, EmptyState, ActivityHeatmap, Icon],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.css',
})
export class Dashboard implements OnInit {
  private readonly api = inject(ApiService);

  protected readonly stats = signal<Stats | null>(null);
  protected readonly loading = signal(true);
  protected readonly error = signal('');

  /** One row per Leitner box, with the bar width relative to the fullest box. */
  protected readonly boxes = computed(() => {
    const perBox = this.stats()?.cards_per_box ?? {};
    const rows = [1, 2, 3, 4, 5].map((box) => ({
      box,
      count: perBox[String(box)] ?? 0,
      days: INTERVAL_DAYS[box],
    }));
    const max = Math.max(1, ...rows.map((r) => r.count));
    return rows.map((r) => ({ ...r, width: (r.count / max) * 100 }));
  });

  /** Reviews today counted towards the daily goal (capped at the goal). */
  protected readonly goalValue = computed(() => {
    const s = this.stats();
    return s ? Math.min(s.reviewed_today, s.daily_goal) : 0;
  });
  protected readonly goalPercent = computed(() => {
    const s = this.stats();
    return s && s.daily_goal > 0 ? (this.goalValue() / s.daily_goal) * 100 : 0;
  });
  protected readonly goalReached = computed(() => {
    const s = this.stats();
    return !!s && s.reviewed_today >= s.daily_goal;
  });

  /** A short nudge that depends on whether the user has studied today. */
  protected readonly streakMessage = computed(() => {
    const s = this.stats();
    if (!s) return '';
    if (s.reviewed_today > 0) {
      return s.current_streak > 1
        ? `Nice, you studied ${s.current_streak} days in a row.`
        : 'Nice, you studied today. Come back tomorrow to keep your streak going.';
    }
    return s.current_streak > 0
      ? `Review a card today to keep your ${s.current_streak}-day streak.`
      : 'Review a card today to start a streak.';
  });

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getStats().subscribe({
      next: (stats) => {
        this.stats.set(stats);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(httpErrorMessage(err, 'Could not load your stats.'));
        this.loading.set(false);
      },
    });
  }
}
