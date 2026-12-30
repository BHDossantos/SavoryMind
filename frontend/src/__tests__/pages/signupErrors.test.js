/** Sign-up failure messages a new customer can act on. */
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

jest.mock('next/router', () => ({
  useRouter: () => ({ push: jest.fn(), replace: jest.fn(), back: jest.fn(), query: { type: 'restaurant' }, isReady: true }),
}));
jest.mock('next-auth/react', () => ({ signIn: jest.fn() }));
const mockRegister = jest.fn();
jest.mock('../../context/AuthContext', () => ({ useAuth: () => ({ register: mockRegister }) }));

const SignupPage = require('../../pages/signup').default;

beforeEach(() => {
  mockRegister.mockReset();
  global.fetch = jest.fn(() => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) }));
});

function fill({ name = 'Trattoria Roma', email = 'owner@example.com', password = 'secret12' } = {}) {
  const [nameInput, emailInput, passwordInput] = screen.getAllByRole('textbox').concat(document.querySelector('input[type=password]'));
  fireEvent.change(nameInput, { target: { value: name } });
  fireEvent.change(emailInput, { target: { value: email } });
  fireEvent.change(passwordInput, { target: { value: password } });
  fireEvent.submit(passwordInput.closest('form'));
}

test('an address the server would reject is caught before sending', async () => {
  render(<SignupPage />);
  await waitFor(() => expect(global.fetch).toHaveBeenCalled());
  fill({ email: 'a@b' });
  expect(await screen.findByText(/Enter a valid email address/)).toBeTruthy();
  expect(mockRegister).not.toHaveBeenCalled();
});

test('a server that is down reads as "not answering", not as a half-saved change', async () => {
  mockRegister.mockRejectedValue(new Error("We couldn't confirm the result. Check whether your change completed before trying again."));
  render(<SignupPage />);
  await waitFor(() => expect(global.fetch).toHaveBeenCalled());
  fill();
  expect(await screen.findByText(/isn't answering right now/)).toBeTruthy();
  expect(mockRegister).toHaveBeenCalledWith('owner@example.com', 'secret12', 'Trattoria Roma', 'restaurant');
});

test('"Email already registered." still shows as the server wrote it', async () => {
  mockRegister.mockRejectedValue(new Error('Email already registered.'));
  render(<SignupPage />);
  await waitFor(() => expect(global.fetch).toHaveBeenCalled());
  fill();
  expect(await screen.findByText('Email already registered.')).toBeTruthy();
});
