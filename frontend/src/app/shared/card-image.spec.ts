import { ComponentFixture, TestBed } from '@angular/core/testing';

import { CardImage } from './card-image';

describe('CardImage', () => {
  let fixture: ComponentFixture<CardImage>;
  const img = () => (fixture.nativeElement as HTMLElement).querySelector('img');

  async function render(url: string | undefined): Promise<void> {
    fixture = TestBed.createComponent(CardImage);
    fixture.componentRef.setInput('url', url);
    await fixture.whenStable();
  }

  it('shows the picture lazily, without sending the page address', async () => {
    await render('https://example.com/cell.png');
    expect(img()?.getAttribute('src')).toBe('https://example.com/cell.png');
    expect(img()?.getAttribute('loading')).toBe('lazy');
    expect(img()?.getAttribute('referrerpolicy')).toBe('no-referrer');
    expect(img()?.alt).toBe('Picture for this card');
  });

  it('shows nothing without an address', async () => {
    await render('');
    expect(img()).toBeNull();
    await render(undefined);
    expect(img()).toBeNull();
  });

  it('hides a picture that does not load, and tries again for a new address', async () => {
    await render('https://example.com/missing.png');
    img()!.dispatchEvent(new Event('error'));
    await fixture.whenStable();
    expect(img()).toBeNull();
    fixture.componentRef.setInput('url', 'https://example.com/other.png');
    await fixture.whenStable();
    expect(img()?.getAttribute('src')).toBe('https://example.com/other.png');
  });
});
