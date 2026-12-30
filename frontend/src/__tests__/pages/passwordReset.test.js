/**
 * Forgotten password on the sign-in page: ask for a link, then set a new
 * password from the /login#reset=<token> link in the email.
 */
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

jest.mock('next/router', () => ({
  useRouter: () => ({ push: jest.fn(), replace: jest.fn(), back: jest.fn(), query: {}, isReady: true }),
}));
jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));
const mockLogin = jest.fn();
jest.mock('../../context/AuthContext', () => ({ useAuth: () => ({ login: mockLogin }) }));

const LoginPage = require('../../pages/login').default;

function mockFetch(handler) {
  global.fetch = jest.fn((url, opts) => {
    if (String(url).includes('/api/auth/providers-list')) {
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) });
    }
    return handler(String(url), opts);
  });
}

beforeEach(() => {
  mockLogin.mockReset();
  window.history.replaceState(null, '', '/login');
});

test('"Forgot your password?" sends a reset link for the typed email', async () => {
  mockFetch(() => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ ok: true }) }));
  render(<LoginPage />);
  fireEvent.click(screen.getByRole('button', { name: 'Forgot your password?' }));
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'owner@example.com' } });
  fireEvent.click(screen.getByRole('button', { name: 'Send me a link' }));
  await waitFor(() => expect(screen.getByRole('status').textContent).toMatch(/we've sent a link/));
  const [url, opts] = global.fetch.mock.calls.find(([u]) => String(u).includes('password-reset/request'));
  expect(url).toBe('/backend/api/account/password-reset/request');
  expect(JSON.parse(opts.body)).toEqual({ email: 'owner@example.com', language: expect.any(String) });
});

test('a server that is down gives a clear message, not raw HTML', async () => {
  mockFetch(() => Promise.resolve({ ok: false, status: 502, json: () => Promise.reject(new Error('not json')) }));
  render(<LoginPage />);
  fireEvent.click(screen.getByRole('button', { name: 'Forgot your password?' }));
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'owner@example.com' } });
  fireEvent.click(screen.getByRole('button', { name: 'Send me a link' }));
  await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/isn't answering right now/));
});

test('the email link opens the new-password form and returns to sign-in when saved', async () => {
  window.history.replaceState(null, '', '/login#reset=abc.def');
  mockFetch(() => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ ok: true }) }));
  render(<LoginPage />);
  await screen.findByRole('heading', { name: 'Choose a new password' });
  // The token is taken out of the address bar straight away.
  expect(window.location.hash).toBe('');

  fireEvent.change(screen.getByLabelText('New password'), { target: { value: 'newpass1' } });
  fireEvent.change(screen.getByLabelText('Repeat the new password'), { target: { value: 'different' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save the new password' }));
  expect(screen.getByRole('alert').textContent).toBe('The two passwords are different.');

  fireEvent.change(screen.getByLabelText('Repeat the new password'), { target: { value: 'newpass1' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save the new password' }));
  await waitFor(() => expect(screen.getByRole('status').textContent).toMatch(/Your password is changed/));
  const [, opts] = global.fetch.mock.calls.find(([u]) => String(u).includes('password-reset/confirm'));
  expect(JSON.parse(opts.body)).toEqual({ token: 'abc.def', password: 'newpass1' });
});

test('an expired link shows the server explanation', async () => {
  window.history.replaceState(null, '', '/login#reset=old.token');
  mockFetch(() => Promise.resolve({ ok: false, status: 400, json: () => Promise.resolve({ detail: 'This reset link is invalid, expired, or already used.' }) }));
  render(<LoginPage />);
  await screen.findByRole('heading', { name: 'Choose a new password' });
  fireEvent.change(screen.getByLabelText('New password'), { target: { value: 'newpass1' } });
  fireEvent.change(screen.getByLabelText('Repeat the new password'), { target: { value: 'newpass1' } });
  fireEvent.click(screen.getByRole('button', { name: 'Save the new password' }));
  await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/invalid, expired, or already used/));
});

test('sign-in that cannot reach the server says so plainly', async () => {
  mockFetch(() => Promise.resolve({ ok: true, json: () => Promise.resolve({}) }));
  mockLogin.mockRejectedValue(new Error("We couldn't confirm the result. Check whether your change completed before trying again."));
  render(<LoginPage />);
  fireEvent.change(screen.getByPlaceholderText('you@email.com'), { target: { value: 'a@b.com' } });
  fireEvent.change(screen.getByPlaceholderText('••••••••'), { target: { value: 'secret12' } });
  fireEvent.click(screen.getAllByRole('button').find((b) => /^sign in$/i.test(b.textContent.trim())));
  await waitFor(() => expect(screen.getByText(/isn't answering right now/)).toBeTruthy());
});
