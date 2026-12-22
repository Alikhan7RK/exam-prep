import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

/**
 * Line icons drawn on a 24×24 grid with 1.75px round strokes (docs/DESIGN.md).
 * Decorative by default; pass `label` when the icon is the only content of a control.
 */
const PATHS = {
  sun: 'M12 4V2.5M12 21.5V20M4 12H2.5M21.5 12H20M6.3 6.3 5.2 5.2M18.8 18.8l-1.1-1.1M6.3 17.7l-1.1 1.1M18.8 5.2l-1.1 1.1M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  moon: 'M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z',
  flame:
    'M12 21.5c3.9 0 6.5-2.6 6.5-6.2 0-3.3-2.3-5.6-3.6-7.9-.6 1.6-1.4 2.6-2.4 3.1.2-2.9-.9-5.8-3.4-8 .2 3.2-1.4 5.3-2.9 7.3-1.2 1.6-1.7 3.3-1.7 5.1 0 3.9 2.6 6.6 7.5 6.6Z',
  notes: 'M7 3.5h7.5L19 8v12.5H7ZM14.5 3.5V8H19M10 12h6M10 15.5h6M10 9h2',
  repeat:
    'M17 2.5 20.5 6 17 9.5M3.5 11V9.5A3.5 3.5 0 0 1 7 6h13.5M7 21.5 3.5 18 7 14.5M20.5 13v1.5A3.5 3.5 0 0 1 17 18H3.5',
  quiz: 'M4 4.5h16v15H4ZM8 10l2 2 4-4M8 15.5h8',
  chart: 'M4 20.5h16M7 17v-5M12 17V7M17 17v-8',
  tag: 'M3.5 12.6V3.5h9.1l8 8-9.1 9.1ZM8 8h.01',
  box: 'M3.5 7.5 12 3l8.5 4.5v9L12 21l-8.5-4.5ZM3.5 7.5 12 12l8.5-4.5M12 12v9',
  pencil: 'm14.5 5.5 4 4M4 20l1-5L16.5 3.5a2.1 2.1 0 0 1 3 3L8 18Z',
  x: 'M6 6l12 12M18 6 6 18',
  check: 'm4.5 12.5 5 5 10-11',
  bulb: 'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3Z',
  compass: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM15.5 8.5l-2 5-5 2 2-5Z',
  plus: 'M12 5v14M5 12h14',
  upload: 'M12 15V3.5M7.5 8 12 3.5 16.5 8M4 15v4.5h16V15',
  download: 'M12 3.5V15M7.5 10.5 12 15l4.5-4.5M4 15v4.5h16V15',
  copy: 'M8 8h12v12H8ZM16 8V4H4v12h4',
  link: 'M10 14a4.5 4.5 0 0 0 6.4 0l3-3a4.5 4.5 0 0 0-6.4-6.4l-1.2 1.2M14 10a4.5 4.5 0 0 0-6.4 0l-3 3a4.5 4.5 0 0 0 6.4 6.4l1.2-1.2',
  trash: 'M4 6.5h16M9 6.5V4h6v2.5M6.5 6.5l1 14h9l1-14',
  arrowLeft: 'M19 12H5M11 6l-6 6 6 6',
  arrowRight: 'M5 12h14M13 6l6 6-6 6',
  layers: 'M12 3 2.5 8 12 13l9.5-5ZM2.5 12.5 12 17.5l9.5-5M2.5 16.5 12 21.5l9.5-5',
  target:
    'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 16.5a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9ZM12 12h.01',
  calendar: 'M4 6h16v14.5H4ZM4 10.5h16M8.5 3.5v4M15.5 3.5v4',
  inbox: 'M3.5 13.5 6 5h12l2.5 8.5v6h-17ZM3.5 13.5H9l1 2.5h4l1-2.5h5.5',
  speaker: 'M4 9.5h3.5L12 5.5v13l-4.5-4H4ZM15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11',
  clock: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 7.5V12l3 2',
  star: 'M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.9Z',
  undo: 'M9 14 4 9l5-5M4 9h10.5a5.5 5.5 0 0 1 0 11H11',
  search: 'M10.5 17.5a7 7 0 1 0 0-14 7 7 0 0 0 0 14ZM20.5 20.5l-5-5',
  sparkle: 'M12 3.5 13.8 10 20.5 12l-6.7 2-1.8 6.5-1.8-6.5L3.5 12l6.7-2Z',
  logout: 'M14.5 4.5h5v15h-5M10 16.5l4.5-4.5L10 7.5M14.5 12H3.5',
} as const;

export type IconName = keyof typeof PATHS;

@Component({
  selector: 'app-icon',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <svg
      viewBox="0 0 24 24"
      [attr.width]="size()"
      [attr.height]="size()"
      [attr.fill]="filled() ? 'currentColor' : 'none'"
      stroke="currentColor"
      stroke-width="1.75"
      stroke-linecap="round"
      stroke-linejoin="round"
      [attr.aria-hidden]="label() ? null : 'true'"
      [attr.aria-label]="label() || null"
      [attr.role]="label() ? 'img' : null"
      focusable="false"
    >
      <path [attr.d]="path()" />
    </svg>
  `,
  styles: `
    :host {
      display: inline-flex;
      flex: none;
      line-height: 0;
    }
  `,
})
export class Icon {
  readonly name = input.required<IconName>();
  readonly size = input(20);
  readonly label = input('');
  /** Fill the shape with the current colour (e.g. a set star). */
  readonly filled = input(false);
  protected readonly path = computed(() => PATHS[this.name()]);
}
