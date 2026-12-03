/**
 * Store-screenshot fixture mode must never ship in a store build.
 * See services/screenshotFixtures.js and .github/workflows/store-screenshots.yml.
 */
const fs = require('fs');
const path = require('path');

const FLAG = 'EXPO_PUBLIC_SCREENSHOT_FIXTURES';
const root = path.join(__dirname, '..');

describe('screenshot fixture mode guard', () => {
  const saved = { ...process.env };
  afterEach(() => { process.env = { ...saved }; jest.resetModules(); });

  test('eas.json and app.json never set the flag', () => {
    expect(fs.readFileSync(path.join(root, 'eas.json'), 'utf8')).not.toContain(FLAG);
    expect(fs.readFileSync(path.join(root, 'app.json'), 'utf8')).not.toContain(FLAG);
  });

  test('babel config refuses to bundle the flag inside an EAS build', () => {
    process.env.EAS_BUILD = 'true';
    process.env[FLAG] = '1';
    const config = require('../babel.config.js');
    expect(() => config({ cache: () => {} })).toThrow(/EAS build/);
  });

  test('babel config is unaffected outside EAS or without the flag', () => {
    delete process.env[FLAG];
    process.env.EAS_BUILD = 'true';
    const config = require('../babel.config.js');
    expect(() => config({ cache: () => {} })).not.toThrow();
  });

  test('fixture mode is off when the flag is not set', () => {
    delete process.env[FLAG];
    const { SCREENSHOT_MODE } = require('../services/screenshotFixtures');
    expect(SCREENSHOT_MODE).toBe(false);
  });

  test('fixtures answer the screens they cover and reject unknown reads', async () => {
    const { fixtureRequest } = require('../services/screenshotFixtures');
    const me = await fixtureRequest('/api/auth/me');
    expect(me.account_type).toBe('restaurant');
    expect(Array.isArray(await fixtureRequest('/api/restaurant/bookings'))).toBe(true);
    await expect(fixtureRequest('/api/unknown')).rejects.toThrow();
    await expect(fixtureRequest('/api/menu', { method: 'POST' })).resolves.toEqual({ ok: true });
  });
});
