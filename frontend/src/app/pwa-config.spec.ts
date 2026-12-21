import ngsw from '../../ngsw-config.json';

/** The service worker may cache the app's own static files, never API responses. */
describe('service worker config', () => {
  it('has no data groups, so no API response is ever cached', () => {
    expect('dataGroups' in ngsw).toBe(false);
  });

  it('caches only static files', () => {
    const files = ngsw.assetGroups.flatMap((group) => group.resources.files);
    expect(files.length).toBeGreaterThan(0);
    for (const file of files) {
      expect(file).not.toMatch(/api/);
      expect(file).toMatch(/^\/(index\.html|[^/]*\.\w+|\*\.\w+|(icons|media|i18n)\/\*\*)$/);
    }
  });

  it('leaves API and admin addresses to the server', () => {
    expect(ngsw.navigationUrls).toEqual(expect.arrayContaining(['!/api/**', '!/admin/**']));
  });
});
