// Lighthouse CI runs this before each page (see lighthouserc.cjs): it logs in as the
// seed_demo user, so /decks is measured with the user's decks rather than the login page.
module.exports = async (browser, context) => {
  if (!context.url.endsWith('/decks')) return;
  const page = await browser.newPage();
  const origin = new URL(context.url).origin;
  await page.goto(`${origin}/login`);
  await page.waitForSelector('input[formcontrolname=username]');
  await page.type('input[formcontrolname=username]', 'demo');
  await page.type('input[formcontrolname=password]', 'exam-prep-demo');
  await Promise.all([page.waitForNavigation(), page.click('button[type=submit]')]);
  await page.waitForSelector('.deck-list a');
  await page.close();
};
