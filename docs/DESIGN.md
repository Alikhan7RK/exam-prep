# exam-prep design: Ink & Highlighter

## Direction

Students make exam notes with two tools: a fineliner and a highlighter. exam-prep
looks like those notes after a good study session. The text is set in deep green
ink on pale sage paper. A lime highlighter marks the one thing that matters on each
screen: the key words of a heading, the progress through a review, the card you
just got right.

- **Scene:** a student at a desk or in a library, on a laptop or a phone, often
  late in the evening before an exam. Light mode is the default, and dark mode
  ("lamp off") follows the system or the toggle.
- **Refuses:** the generic SaaS look (blue buttons, grey cards, emoji icons). It
  also avoids the obvious opposite, a neon-on-black "productivity" dashboard.
- **Signature move: the highlighter swipe.** A slightly skewed, ragged-edged lime
  stroke drawn behind text with CSS (`.hl`). It is used sparingly: one phrase per
  page heading, the active nav link, the review progress bar and the "I knew it"
  flash. Nothing else on the page is lime, so the swipe always means "this is the
  thing".
- **Flashcards are index cards.** Cards have small corners, a sage header rule like
  the red line on an index card, and a real paper-like lift when they flip.

## Typography

Both families are from Google Fonts, self-hosted through Fontsource
(`@fontsource-variable/*`), so no request goes to Google at runtime.

| Role | Family | Why |
| ---- | ------ | --- |
| Display: headings, card questions, big numbers | **Bricolage Grotesque** (variable, 200–800, optical size) | A grotesque with ink traps and a hand-printed warmth, which suits notes. It is condensed at display sizes and wide at small ones. |
| Text: body, UI, answers | **Atkinson Hyperlegible Next** (variable, 200–800) | Designed by the Braille Institute for legibility. It has clearly different shapes for l/I/1 and O/0, which matters when you read answers quickly. |

```css
--font-display: 'Bricolage Grotesque Variable', 'Segoe UI', system-ui, sans-serif;
--font-text: 'Atkinson Hyperlegible Next Variable', system-ui, sans-serif;
```

Type scale (rem; the root is 16px):

| Token | Size | Use |
| ----- | ---- | --- |
| `--text-xs` | 0.8125 | badges, captions |
| `--text-sm` | 0.9375 | secondary text, labels |
| `--text-md` | 1.0625 | body (Atkinson runs small) |
| `--text-lg` | 1.25 | card answers, lead text |
| `--text-xl` | 1.625 | h2 |
| `--text-2xl` | 2.25 | h1 |
| `--text-3xl` | clamp(2.5rem, 6vw, 4rem) | landing hero, review summary numbers |
| card question | clamp(1.5rem, 4vw, 2.5rem) | review, study and quiz cards |

Headings use Bricolage at weight 700 with letter-spacing −0.02em. Numbers in
stats use `font-variant-numeric: tabular-nums`.

## Colour

The colour strategy is **committed ink plus one highlighter**. Deep green carries
the shell: the brand, primary buttons, links and the active state. Lime is reserved
for the highlighter swipe. Two more markers carry meaning only:

- pink means "missed" (wrong answers, delete);
- amber means "due" (cards due today).

All text pairs below meet WCAG AA. Checked: text on ground 14.4:1 light and 15.6:1
dark; muted text at least 5.5:1; primary button text 7.8:1 light and 10.2:1 dark.

| Token | Light | Dark | Use |
| ----- | ----- | ---- | --- |
| `--bg` | `#EEF1EA` sage paper | `#0E1512` | page ground |
| `--surface` | `#FFFFFF` | `#16201B` | cards, inputs, navbar |
| `--surface-2` | `#F6F8F3` | `#1C2822` | sunken areas, card backs |
| `--border` | `#D9DFD4` | `#2A3730` | dividers, card edges |
| `--input-border` | `#B4BEAD` | `#3E4D44` | form controls |
| `--text` | `#17221D` | `#E5EEE8` | body text |
| `--muted` | `#56635B` | `#9BABA1` | secondary text |
| `--primary` | `#0B5D4B` bottle-green ink | `#6EDBB7` mint ink | buttons, links, focus |
| `--primary-strong` | `#07473A` | `#9BEBCF` | hover, pressed |
| `--primary-soft` | `#DDEFE6` | `#1B3A30` | selected rows, tag chips |
| `--on-primary` | `#FFFFFF` | `#0B1F18` | text on primary |
| `--marker` | `#D9F45B` lime | `#D4F25A` | highlighter swipe only |
| `--marker-ink` | `#17221D` | `#10180F` | text on the marker |
| `--miss` | `#C2185B` | `#FF7DB0` | "I didn't", errors, delete |
| `--miss-soft` | `#FCE4EE` | `#3A1B29` | miss flash, error boxes |
| `--due` | `#8A5300` | `#FFC15E` | "due" text |
| `--due-soft` | `#FFE7B8` | `#3A2C12` | "due" badges |
| `--success` | `#1E7A45` | `#6BDB8F` | "I knew it" text |
| `--success-soft` | `#E1F5E6` | `#173524` | knew-it flash |

The activity heatmap uses one sequential ramp, from paper through lime to ink, so
more reviews read as more ink:

| | 0 | 1 | 2 | 3 | 4 |
| - | - | - | - | - | - |
| light | `#E3E8DE` | `#CFEFA0` | `#8FD27A` | `#3E9E62` | `#0B5D4B` |
| dark | `#1E2924` | `#2D4A2E` | `#3F7A45` | `#79C25E` | `#D4F25A` |

Leitner boxes 1–5 use the same ramp (steps 1–4 plus ink), so a card visibly
"inks in" as it climbs.

## Spacing, radius, shadows

The spacing scale is based on 4px. Use the tokens, not ad-hoc values.

| Token | Value | | Token | Value |
| ----- | ----- | - | ----- | ----- |
| `--space-1` | 0.25rem (4px) | | `--space-5` | 1.5rem (24px) |
| `--space-2` | 0.5rem (8px) | | `--space-6` | 2rem (32px) |
| `--space-3` | 0.75rem (12px) | | `--space-7` | 3rem (48px) |
| `--space-4` | 1rem (16px) | | `--space-8` | 4rem (64px) |

There is more space above a heading than below it. The content column is 960px
wide (review cards up to 720px), with 16px side padding on phones and 24px from
640px up.

**Radius:**
- `--radius-sm` 6px: badges, inputs, index cards.
- `--radius` 10px: buttons, panels.
- `--radius-lg` 16px: large panels, landing mock.
- `--radius-pill` 999px: tags.

Flashcards keep the small radius, because index cards have small corners.

**Shadows** are ink-tinted, with a vertical offset and a soft blur. There are no
coloured glows and no hard offset shadows.

```css
--shadow-1: 0 1px 2px rgb(23 34 29 / 6%), 0 1px 3px rgb(23 34 29 / 8%);   /* resting cards */
--shadow-2: 0 6px 16px -4px rgb(23 34 29 / 14%), 0 2px 4px rgb(23 34 29 / 6%); /* hover */
--shadow-3: 0 24px 48px -16px rgb(23 34 29 / 30%), 0 4px 10px rgb(23 34 29 / 8%); /* flashcard */
```

Dark mode uses the same offsets with black at a higher alpha.

## Components

- **Buttons:**
  - Primary: filled ink with `--on-primary` text, Atkinson 700, radius 10px, 44px
    minimum height.
  - Secondary: surface with an ink border.
  - Quiet: text only, with a primary-soft hover.
  - Danger: miss text with a miss-soft hover.
  - Pressed: moves down 1px. Disabled: 50% opacity.
- **Inputs:** surface, 1px `--input-border`, radius 6px, 44px high. Focus shows a
  2px primary outline offset by 2px (`:focus-visible` everywhere). The caret and
  text selection use the primary colour and the marker.
- **Links:** primary ink, not underlined. On hover a highlighter underline
  (a 0.35em marker band at the baseline) grows from the left. Inline links in body
  text keep a thin underline at 0.2em offset, so they are not colour-only.
- **Tags:** pill, primary-soft fill, primary text, `#` prefix.
- **Badges:** small label chips. Use `--due-soft` and `--due` for
  "N due", and the box ramp for "Box 3".
- **Icons:** inline SVG, 24×24 grid, 1.75px round strokes, `currentColor` (an
  `<app-icon>` component). There are no emoji icons.
- **Panels:** surface, 1px border, radius 10px, `--shadow-1`. Never nest panels.

## Motion

- **Easing:** `--ease-out: cubic-bezier(0.22, 1, 0.36, 1)` for things arriving,
  and `--ease-in-out: cubic-bezier(0.65, 0, 0.35, 1)` for the flip.
- **Durations:** `--dur-fast` 120ms (hover), `--dur` 220ms (UI), `--dur-slow` 600ms
  (card flip).
- **The flip:** a real 3D rotation (`perspective: 1600px`, `rotateY(180deg)`, the
  back face hidden). The question is on the front and the answer on the back, and
  the card keeps its size, so nothing below it moves.
- **Answer feedback:**
  - "I knew it": a lime highlighter swipe across the card, and the card lifts away
    up and to the right.
  - "I didn't": a pink flash, and the card shakes once and drops back.
  - Either way the next card deals in from below. The whole sequence is about 450ms.
- **Toasts** slide up 8px and fade in, stay for 3.2s, then fade out.
- **Reduced motion:** with `prefers-reduced-motion: reduce`, flips become an
  instant cross-fade, there are no shakes or flies, and toasts appear without
  sliding. Every component honours it, plus a global safety net in `styles.css`.

## Do and don't

- **Do:** use one highlighter swipe per view, use ink for structure, use real SVG
  icons and use tabular numbers in stats.
- **Don't:** use lime for anything that isn't the highlighter, nest cards,
  underline every link, use emoji as icons, use gradient text or use a coloured
  bar down one side of a box.
