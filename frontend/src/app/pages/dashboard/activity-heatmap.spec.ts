import { registerLocaleData } from '@angular/common';
import localeKk from '@angular/common/locales/kk';
import localeRu from '@angular/common/locales/ru';
import { TestBed } from '@angular/core/testing';

import { ActivityDay } from '../../core/models';
import { ActivityHeatmap, activityLevel, weekdayNames } from './activity-heatmap';

function days(start: string, reviewed: number[]): ActivityDay[] {
  const [y, m, d] = start.split('-').map(Number);
  return reviewed.map((count, i) => {
    const date = new Date(y, m - 1, d + i);
    const iso = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
      date.getDate(),
    ).padStart(2, '0')}`;
    return { date: iso, reviewed: count, correct: Math.floor(count / 2) };
  });
}

describe('activityLevel', () => {
  it('maps review counts to colour levels 0–4', () => {
    expect([0, 1, 4, 5, 9, 10, 19, 20, 300].map(activityLevel)).toEqual([
      0, 1, 1, 2, 2, 3, 3, 4, 4,
    ]);
  });
});

describe('ActivityHeatmap', () => {
  async function render(activity: ActivityDay[]): Promise<HTMLElement> {
    const fixture = TestBed.createComponent(ActivityHeatmap);
    fixture.componentRef.setInput('days', activity);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('puts each day in its weekday column and week row', async () => {
    // 2026-12-16 is a Wednesday.
    const el = await render(days('2026-12-16', [0, 3, 25, 0, 0, 7]));
    const cells = Array.from(el.querySelectorAll<HTMLElement>('.heatmap .cell'));
    expect(cells.map((c) => c.style.gridColumn)).toEqual(['3', '4', '5', '6', '7', '1']);
    expect(cells.map((c) => c.style.gridRow)).toEqual(['2', '2', '2', '2', '2', '3']);
    expect(cells.map((c) => c.dataset['level'])).toEqual(['0', '1', '4', '0', '0', '2']);
  });

  it('describes each day and the whole period', async () => {
    const el = await render(days('2026-12-16', [0, 3]));
    const cells = el.querySelectorAll<HTMLElement>('.heatmap .cell');
    expect(cells[0].title).toBe('Wed, Dec 16: no reviews');
    expect(cells[1].title).toBe('Thu, Dec 17: 3 cards reviewed, 1 correct');
    expect(el.querySelector('.heatmap')!.getAttribute('aria-label')).toBe(
      'Review activity: 3 cards reviewed on 1 of the last 2 days.',
    );
  });
});

describe('weekdayNames', () => {
  it('names the weekdays Monday first in the UI language', () => {
    registerLocaleData(localeRu, 'ru');
    registerLocaleData(localeKk, 'kk');
    expect(weekdayNames('en')).toEqual(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']);
    expect(weekdayNames('ru')[0]).toBe('пн');
    expect(weekdayNames('kk')[0]).toBe('дс');
  });
});
