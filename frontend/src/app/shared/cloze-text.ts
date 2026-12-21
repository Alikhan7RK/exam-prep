import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

/** Three or more underscores: a blank in a fill-in-the-blank question. */
const BLANK_RE = /_{3,}/;

type Part = { text: string } | { fill: string } | { blank: true };

/**
 * Card text where "____" is drawn as a blank to fill in. Given the card's
 * answer (on the back of the card), each blank shows the hidden word instead,
 * highlighted: several blanks take the answer's comma-separated parts in order.
 */
@Component({
  selector: 'app-cloze-text',
  changeDetection: ChangeDetectionStrategy.OnPush,
  // Every part is an element, so the whitespace between them is dropped.
  template: `@for (part of parts(); track $index) {
    @if ('text' in part) {
      <span>{{ part.text }}</span>
    } @else if ('fill' in part) {
      <mark class="filled">{{ part.fill }}</mark>
    } @else {
      <span class="blank"><span class="visually-hidden" i18n>blank</span></span>
    }
  }`,
  styles: `
    .blank {
      display: inline-block;
      width: 3.5em;
      height: 0.9em;
      margin: 0 0.1em;
      vertical-align: -0.05em;
      border-bottom: 0.14em solid var(--primary);
      background: linear-gradient(transparent 55%, var(--marker-band) 55%);
      border-radius: 2px;
    }
    .filled {
      padding: 0 0.15em;
      color: var(--text);
      font-weight: 700;
      background: var(--marker-band);
      border-radius: 3px;
    }
  `,
})
export class ClozeText {
  readonly text = input.required<string>();
  /** The card's answer: fills the blanks in when given. */
  readonly answer = input<string>();

  protected readonly parts = computed<Part[]>(() => {
    const pieces = this.text().split(BLANK_RE);
    const blanks = pieces.length - 1;
    const answer = this.answer();
    let fills: string[] = [];
    if (answer && blanks === 1) fills = [answer];
    else if (answer && blanks > 1) {
      const split = answer.split(', ');
      if (split.length === blanks) fills = split;
    }
    const parts: Part[] = [];
    pieces.forEach((text, i) => {
      if (text) parts.push({ text });
      if (i < blanks) parts.push(fills[i] ? { fill: fills[i] } : { blank: true });
    });
    return parts;
  });
}
