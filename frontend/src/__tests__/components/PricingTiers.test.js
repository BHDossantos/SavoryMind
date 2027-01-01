/**
 * The founding offer ended on 31 Dec 2026. Guard against it coming back on
 * the pricing card in either language, and keep the single plan visible.
 */
import React from 'react';
import { render } from '@testing-library/react';

jest.mock('next/router', () => ({
  useRouter: () => ({
    push: jest.fn(), replace: jest.fn(), back: jest.fn(),
    query: {}, isReady: true, pathname: '/pricing',
  }),
}));

const PricingTiers = require('../../components/marketing/PricingTiers').default;
const { TIERS } = require('../../components/marketing/PricingTiers');

describe('PricingTiers after the founding offer ended', () => {
  test('Italian card has no founding offer and still shows the plan', () => {
    const { container } = render(<PricingTiers lang="it" />);
    expect(container.textContent).not.toMatch(/fondatori/i);
    expect(container.textContent).not.toMatch(/31 dicembre/);
    expect(container.textContent).toMatch(/€69/);
    expect(container.textContent).toMatch(/Inizia la prova gratuita/);
  });

  test('English card has no founding offer and still shows the plan', () => {
    const { container } = render(<PricingTiers lang="en" />);
    expect(container.textContent).not.toMatch(/founding/i);
    expect(container.textContent).not.toMatch(/31 December/);
    expect(container.textContent).toMatch(/€69/);
    expect(container.textContent).toMatch(/Start your free trial/);
  });

  test('TIERS is still exported for /pricing and /ristoranti', () => {
    expect(TIERS[0]).toMatchObject({ id: 'savorymind', monthly: 69 });
  });
});
