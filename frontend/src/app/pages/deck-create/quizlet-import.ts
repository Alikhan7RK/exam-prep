import { Component, computed, model, signal } from '@angular/core';

type Choice = 'preset' | 'custom';

interface SeparatorOption {
  value: string;
  label: string;
}

/** Counts the cards the API will import: rows with text on both sides of the separator. */
export function countQuizletCards(text: string, separator: string, rowSeparator: string): number {
  if (!separator || !rowSeparator || separator === rowSeparator) return 0;
  const rows = text.replace(/\r\n?/g, '\n').split(rowSeparator);
  return rows.filter((row) => {
    const at = row.indexOf(separator);
    return at > 0 && row.slice(0, at).trim() && row.slice(at + separator.length).trim();
  }).length;
}

/**
 * The Quizlet part of the new-deck form: the exported text and the two separators
 * Quizlet's export asks for (between term and definition, and between cards).
 */
@Component({
  selector: 'app-quizlet-import',
  template: `
    <label>
      <ng-container i18n>Text exported from Quizlet</ng-container>
      <textarea
        rows="10"
        [value]="text()"
        (input)="text.set($any($event.target).value)"
        placeholder="Osmosis ⇥ Water moving across a membrane"
        i18n-placeholder
      ></textarea>
    </label>
    <p class="hint" i18n>
      In Quizlet, open the set, choose <strong>Export</strong> from its ⋯ menu and copy the text.
    </p>

    <div class="separators">
      <fieldset>
        <legend i18n>Between term and definition</legend>
        @for (option of termOptions; track option.value) {
          <label class="choice">
            <input
              type="radio"
              name="term-separator"
              [checked]="termChoice() === 'preset' && separator() === option.value"
              (change)="termChoice.set('preset'); separator.set(option.value)"
            />
            {{ option.label }}
          </label>
        }
        <label class="choice">
          <input
            type="radio"
            name="term-separator"
            [checked]="termChoice() === 'custom'"
            (change)="termChoice.set('custom'); separator.set(customTerm())"
          />
          <ng-container i18n>Custom</ng-container>
        </label>
        @if (termChoice() === 'custom') {
          <input
            class="custom"
            maxlength="10"
            aria-label="Custom separator between term and definition"
            i18n-aria-label
            [value]="customTerm()"
            (input)="customTerm.set($any($event.target).value); separator.set(customTerm())"
          />
        }
      </fieldset>

      <fieldset>
        <legend i18n>Between cards</legend>
        @for (option of rowOptions; track option.value) {
          <label class="choice">
            <input
              type="radio"
              name="row-separator"
              [checked]="rowChoice() === 'preset' && rowSeparator() === option.value"
              (change)="rowChoice.set('preset'); rowSeparator.set(option.value)"
            />
            {{ option.label }}
          </label>
        }
        <label class="choice">
          <input
            type="radio"
            name="row-separator"
            [checked]="rowChoice() === 'custom'"
            (change)="rowChoice.set('custom'); rowSeparator.set(customRow())"
          />
          <ng-container i18n>Custom</ng-container>
        </label>
        @if (rowChoice() === 'custom') {
          <input
            class="custom"
            maxlength="10"
            aria-label="Custom separator between cards"
            i18n-aria-label
            [value]="customRow()"
            (input)="customRow.set($any($event.target).value); rowSeparator.set(customRow())"
          />
        }
      </fieldset>
    </div>

    @if (text().trim()) {
      <p class="found" role="status" i18n>
        {found(), plural,
          =0 {No cards found yet: check the separators.}
          =1 {1 card found}
          other {{{ found() }} cards found}
        }
      </p>
    }
  `,
  styles: `
    :host {
      display: grid;
      gap: var(--space-3);
    }
    .separators {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
      gap: var(--space-4);
    }
    fieldset {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: var(--space-2) var(--space-4);
      margin: 0;
      padding: 0;
      border: none;
    }
    legend {
      margin-bottom: var(--space-2);
      padding: 0;
      font-weight: 700;
    }
    .choice {
      display: inline-flex;
      align-items: center;
      gap: var(--space-2);
      font-weight: 400;
    }
    .custom {
      width: 6rem;
      min-height: 36px;
      font-family: ui-monospace, monospace;
    }
    .hint,
    .found {
      margin: 0;
      color: var(--muted);
      font-size: var(--text-sm);
    }
    .found {
      font-weight: 700;
    }
  `,
})
export class QuizletImport {
  readonly text = model('');
  readonly separator = model('\t');
  readonly rowSeparator = model('\n');

  protected readonly termOptions: SeparatorOption[] = [
    { value: '\t', label: $localize`Tab` },
    { value: ',', label: $localize`Comma` },
  ];
  protected readonly rowOptions: SeparatorOption[] = [
    { value: '\n', label: $localize`New line` },
    { value: ';', label: $localize`Semicolon` },
  ];
  protected readonly termChoice = signal<Choice>('preset');
  protected readonly rowChoice = signal<Choice>('preset');
  protected readonly customTerm = signal(' - ');
  protected readonly customRow = signal('|');

  protected readonly found = computed(() =>
    countQuizletCards(this.text(), this.separator(), this.rowSeparator()),
  );
}
