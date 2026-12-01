import { render, screen } from '@testing-library/react';
import Terms from '../src/pages/legal/terms';
import Refunds from '../src/pages/legal/refunds';
import Privacy from '../src/pages/legal/privacy';
import { OPERATOR } from '../src/lib/legal';

jest.mock('next/head', () => ({ __esModule: true, default: () => null }));

const bodyText = () => document.body.textContent;

test('terms name the operator, euro prices, cancellation and governing law', () => {
  render(<Terms />);
  const text = bodyText();
  expect(text).toContain(OPERATOR.name);
  expect(text).toContain('21 Emerson Lane, Hollis, New Hampshire, USA');
  expect(text).toContain('Boston, Massachusetts, USA (primary)');
  expect(text).toContain('€69 per month');
  expect(text).toContain('€2 for each party');
  expect(text).toMatch(/governed by Italian law/);
  expect(text).not.toMatch(/currently free/i);
  expect(screen.getByRole('link', { name: 'Cancellation and Refund Policy' }).getAttribute('href')).toBe('/legal/refunds');
});

test('refund policy covers cancellation, trial and per-party fees', () => {
  render(<Refunds />);
  const text = bodyText();
  expect(text).toContain(OPERATOR.name);
  expect(text).toMatch(/Cancel any time/);
  expect(text).toMatch(/never charged for no-shows or cancellations/);
});

test('privacy policy names the controller and Stripe', () => {
  render(<Privacy />);
  const text = bodyText();
  expect(text).toContain(OPERATOR.name);
  expect(text).toMatch(/Stripe/);
  expect(text).not.toMatch(/we don't sell SavoryMind today/);
});

test('no placeholder text on legal pages', () => {
  for (const Page of [Terms, Refunds, Privacy]) {
    const { unmount } = render(<Page />);
    expect(bodyText()).not.toMatch(/\[|TBD|to be confirmed|placeholder/i);
    unmount();
  }
});
