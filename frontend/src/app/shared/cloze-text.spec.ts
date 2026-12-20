import { TestBed } from '@angular/core/testing';

import { ClozeText } from './cloze-text';

async function render(text: string, answer?: string): Promise<HTMLElement> {
  const fixture = TestBed.createComponent(ClozeText);
  fixture.componentRef.setInput('text', text);
  if (answer !== undefined) fixture.componentRef.setInput('answer', answer);
  await fixture.whenStable();
  return fixture.nativeElement as HTMLElement;
}

describe('ClozeText', () => {
  it('leaves text without blanks alone', async () => {
    const el = await render('What is a dict?');
    expect(el.textContent).toBe('What is a dict?');
    expect(el.querySelector('.blank')).toBeNull();
  });

  it('draws a blank for the underscores, read out as "blank"', async () => {
    const el = await render('The ____ is the powerhouse of the cell');
    expect(el.querySelectorAll('.blank')).toHaveLength(1);
    expect(el.textContent).toBe('The blank is the powerhouse of the cell');
    expect(el.textContent).not.toContain('_');
  });

  it('fills the blank in with the answer, highlighted', async () => {
    const el = await render('The ____ is the powerhouse of the cell', 'mitochondria');
    expect(el.querySelector('mark.filled')?.textContent).toBe('mitochondria');
    expect(el.textContent).toBe('The mitochondria is the powerhouse of the cell');
  });

  it('fills several blanks in order', async () => {
    const el = await render('____ is the capital of ____', 'Paris, France');
    expect(Array.from(el.querySelectorAll('mark')).map((m) => m.textContent)).toEqual([
      'Paris',
      'France',
    ]);
  });

  it('keeps blanks when the answer does not split into one part per blank', async () => {
    const el = await render('____ and ____', 'salt');
    expect(el.querySelectorAll('.blank')).toHaveLength(2);
    expect(el.querySelector('mark')).toBeNull();
  });
});
