/**
 * /discover/mood — when the API has no AI configured it answers with a
 * fixed sample ("source": "stub"). The page must say so instead of
 * presenting the canned card as a personalised pick.
 */
import { fireEvent, render, screen } from '@testing-library/react';
import i18n from 'i18next';
import MoodToMealPage from '../../pages/discover/mood';
import { api } from '../../services/api';

jest.mock('../../services/api', () => ({ api: { moodToMeal: jest.fn() } }));
jest.mock('../../lib/analytics', () => ({ track: jest.fn() }));

const RECOMMENDATION = {
  dish: 'Cacio e pepe',
  dish_desc: 'A Roman classic.',
  drink: 'Frascati Superiore',
  drink_desc: 'Bright Lazio white.',
  music_vibe: 'vinyl jazz, late evening',
  dessert: 'Maritozzo con panna',
  share_title: 'Tonight you are: cacio e pepe, Frascati, jazz on vinyl',
  share_subtitle: 'Cozy mood, medium budget, Roman soul',
  cuisine: 'Italian',
};

const EN_NOTICE = 'This is a sample pick. Personalised picks are switched off right now.';
const IT_NOTICE = 'Questa è una proposta di esempio. Le proposte personalizzate sono disattivate in questo momento.';

async function walkToResult({ moodLabel, expLabel, budgetLabel, continueLabel, submitLabel }) {
  render(<MoodToMealPage />);
  fireEvent.click(screen.getByRole('button', { name: new RegExp(moodLabel) }));
  fireEvent.click(screen.getByRole('button', { name: new RegExp(expLabel) }));
  fireEvent.click(screen.getByRole('button', { name: new RegExp(budgetLabel) }));
  fireEvent.click(screen.getByRole('button', { name: new RegExp(continueLabel) }));
  fireEvent.click(screen.getByRole('button', { name: new RegExp(submitLabel) }));
  await screen.findByText(RECOMMENDATION.share_title);
}

const EN = { moodLabel: 'Celebrating', expLabel: 'Social', budgetLabel: 'Special', continueLabel: 'Continue', submitLabel: 'Tell me what to eat' };

afterEach(async () => {
  jest.clearAllMocks();
  await i18n.changeLanguage('en');
});

it('shows an honest sample notice above the card when the API answers with the stub', async () => {
  await i18n.changeLanguage('en');
  api.moodToMeal.mockResolvedValue({ ok: true, source: 'stub', recommendation: RECOMMENDATION, restaurants: [] });
  await walkToResult(EN);
  expect(screen.getByTestId('mood-sample-notice')).toHaveTextContent(EN_NOTICE);
  // The stub content itself is shown unchanged.
  expect(screen.getByText('Cacio e pepe')).toBeInTheDocument();
});

it('shows the notice in Italian when the page is in Italian', async () => {
  await i18n.changeLanguage('it');
  api.moodToMeal.mockResolvedValue({ ok: true, source: 'stub', recommendation: RECOMMENDATION, restaurants: [] });
  await walkToResult({ moodLabel: 'Festa', expLabel: 'In compagnia', budgetLabel: 'Speciale', continueLabel: 'Continua', submitLabel: 'Dimmi cosa mangiare' });
  expect(screen.getByTestId('mood-sample-notice')).toHaveTextContent(IT_NOTICE);
});

it('shows no notice for a real AI pick', async () => {
  await i18n.changeLanguage('en');
  api.moodToMeal.mockResolvedValue({ ok: true, source: 'ai', recommendation: RECOMMENDATION, restaurants: [] });
  await walkToResult(EN);
  expect(screen.queryByTestId('mood-sample-notice')).not.toBeInTheDocument();
});
