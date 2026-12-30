import { authText, friendlyAuthError } from '../../utils/authErrors';

describe('friendlyAuthError', () => {
  const en = authText('en');

  test('transport failures from the request helper read as "not answering"', () => {
    expect(friendlyAuthError(new Error("We couldn't confirm the result. Check whether your change completed before trying again."), 'en')).toBe(en.unreachable);
    expect(friendlyAuthError(new Error('Server is unreachable. It may still be starting up — please wait a moment and try again.'), 'en')).toBe(en.unreachable);
  });

  test('an HTML error page or a bare 5xx never reaches the screen', () => {
    expect(friendlyAuthError(new Error('<!DOCTYPE html><html><body>Service Suspended</body></html>'), 'en')).toBe(en.unreachable);
    expect(friendlyAuthError(new Error('Request failed: 503'), 'en')).toBe(en.unreachable);
    expect(friendlyAuthError(new Error('Bad Gateway'), 'en')).toBe(en.unreachable);
  });

  test('rate limits and list-shaped validation errors get plain words', () => {
    expect(friendlyAuthError(new Error('Request failed: 429'), 'en')).toBe(en.tooMany);
    expect(friendlyAuthError(new Error('[object Object]'), 'en')).toBe(en.checkDetails);
  });

  test("the server's own sentences pass through unchanged", () => {
    expect(friendlyAuthError(new Error('Email already registered.'), 'en')).toBe('Email already registered.');
    expect(friendlyAuthError(new Error('Incorrect email or password.'), 'it')).toBe('Incorrect email or password.');
  });

  test('uses the visitor language and falls back to English', () => {
    expect(friendlyAuthError(new Error('Request failed: 502'), 'it-IT')).toBe(authText('it').unreachable);
    expect(authText('xx')).toBe(authText('en'));
    for (const lang of ['en', 'it', 'es', 'pt', 'fr']) {
      expect(Object.keys(authText(lang)).sort()).toEqual(Object.keys(en).sort());
    }
  });
});
