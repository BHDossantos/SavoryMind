/**
 * Smoke tests for the acquisition (money) marketing pages. Frontend CI runs
 * Jest but not `next build`, so these guard the funnel pages against silent
 * render/import breakage — a broken calculator or guide = lost conversions.
 * They render the page and assert the key funnel copy is present.
 */
import React from 'react';
import { render, fireEvent } from '@testing-library/react';

jest.mock('next/router', () => ({
  useRouter: () => ({
    push: jest.fn(), replace: jest.fn(), back: jest.fn(),
    query: {}, isReady: true, pathname: '/',
  }),
}));

const Calcolatore = require('../../pages/calcolatore-spreco').default;
const Guida = require('../../pages/ridurre-lo-spreco').default;
const ComeFunziona = require('../../pages/come-funziona').default;
const PricingIT = require('../../pages/pricing').default;
const PricingEN = require('../../pages/en/pricing').default;
const { compareCosts } = require('../../components/marketing/CommissionCalculator');

describe('Marketing money pages render', () => {
  test('/calcolatore-spreco renders the calculator + CTA', () => {
    const { container } = render(<Calcolatore />);
    expect(container.textContent).toMatch(/Quanto sta perdendo il tuo ristorante/);
    expect(container.textContent).toMatch(/Calcola quanto perdo/);
    expect(container.textContent).toMatch(/Domande frequenti/);
  });

  test('/ridurre-lo-spreco renders the guide + funnel CTA to the calculator', () => {
    const { container } = render(<Guida />);
    expect(container.textContent).toMatch(/Come ridurre lo spreco alimentare/);
    expect(container.textContent).toMatch(/Calcola il tuo spreco/);
  });

  test('/come-funziona shows the click-through demo instead of a placeholder', () => {
    const { container, getByRole } = render(<ComeFunziona />);
    expect(container.textContent).toMatch(/Prova la demo interattiva/);
    expect(container.textContent).not.toMatch(/Video demo in arrivo/);
    expect(container.textContent).toMatch(/vendite_novembre\.csv/);
    fireEvent.click(getByRole('tab', { name: /Vedi le perdite in euro/ }));
    expect(container.textContent).toMatch(/Stai perdendo circa/);
    fireEvent.click(getByRole('tab', { name: /Lo staff riceve il piano/ }));
    expect(container.textContent).toMatch(/Piano di coaching generato/);
    expect(container.textContent).toMatch(/Esempio dimostrativo/);
  });

  test('/pricing and /en/pricing render the commission check', () => {
    const itPage = render(<PricingIT />);
    expect(itPage.container.textContent).toMatch(/Quanto ti costano oggi le commissioni/);
    expect(itPage.container.textContent).not.toMatch(/Ogni piano include/);
    itPage.unmount();
    const en = render(<PricingEN />);
    expect(en.container.textContent).toMatch(/What do booking commissions cost you today/);
  });
});

describe('compareCosts', () => {
  test('worst case charges the per-party fee on every table', () => {
    const r = compareCosts({ covers: 400, fee: 2, party: 2.5, platformMonthly: 0 });
    expect(r.today).toBe(800);
    expect(r.tables).toBe(160);
    expect(r.withUs).toBe(69 + 2 * 160);
    expect(r.diff).toBe(800 - 389);
  });

  test('says honestly when SavoryMind costs more', () => {
    const r = compareCosts({ covers: 10, fee: 1, party: 2, platformMonthly: 0 });
    expect(r.diff).toBeLessThan(0);
  });

  test('party size below one is treated as one', () => {
    const r = compareCosts({ covers: 5, fee: 0, party: 0, platformMonthly: 0 });
    expect(r.tables).toBe(5);
  });
});
