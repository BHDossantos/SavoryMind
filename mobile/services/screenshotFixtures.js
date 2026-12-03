/**
 * Store-screenshot fixture mode.
 *
 * Feeds generic, made-up data into the REAL screens so the App Store /
 * Google Play screenshot workflow (.github/workflows/store-screenshots.yml)
 * can capture logged-in restaurant screens without a live account, a live
 * API or any network call.
 *
 * It is OFF unless the JavaScript bundle was built with
 * EXPO_PUBLIC_SCREENSHOT_FIXTURES=1. Expo inlines EXPO_PUBLIC_* values at
 * bundle time, so a store build without that variable compiles this branch
 * to `false`. Two guards keep it out of store builds:
 *   1. babel.config.js refuses to bundle when the flag is set inside an EAS
 *      build (EAS_BUILD=true), so no `eas build` can ship it.
 *   2. __tests__/screenshotFixturesGuard.test.js fails if eas.json or
 *      app.json ever sets the flag.
 *
 * All names, numbers and reviews below are invented for the screenshots.
 */

export const SCREENSHOT_MODE = process.env.EXPO_PUBLIC_SCREENSHOT_FIXTURES === '1';

export const FIXTURE_TOKEN = 'screenshot-fixture-token';

/**
 * iOS only: the screen to open, passed as a launch argument
 * (`xcrun simctl launch <device> net.savorymind.app -screenshotRoute bookings`).
 * iOS simulators ask before opening custom-scheme deep links, so the iOS
 * capture uses this instead; Android uses savorymind:/// deep links.
 */
export function screenshotRoute() {
  if (!SCREENSHOT_MODE) return null;
  try {
    const { Platform, Settings } = require('react-native');
    if (Platform.OS !== 'ios') return null;
    const route = Settings.get('screenshotRoute');
    return typeof route === 'string' && /^[a-z-]+$/.test(route) ? route : null;
  } catch {
    return null;
  }
}

function isoDay(offsetDays = 0) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString().slice(0, 10);
}

const USER = {
  id: 1,
  email: 'owner@example.com',
  account_type: 'restaurant',
  display_name: 'Trattoria del Borgo',
  restaurant_name: 'Trattoria del Borgo',
  plan: 'pro',
  language: 'en',
  slug: 'trattoria-del-borgo',
  phone: '+390600000000',
  menu_of_the_day: 'Carciofi alla giudia €9 · Cacio e pepe €14 · Saltimbocca €19 · Tiramisù €7',
  city: 'Rome',
  country: 'IT',
};

const MENU = [
  { id: 1, name: 'Cacio e pepe', category: 'Mains', price: 14, cost: 3.1, profit_margin: 77.9, orders_last_30_days: 412, rating: 4.8, description: 'Tonnarelli, pecorino romano, black pepper' },
  { id: 2, name: 'Carbonara', category: 'Mains', price: 15, cost: 3.9, profit_margin: 74.0, orders_last_30_days: 388, rating: 4.7, description: 'Guanciale, egg yolk, pecorino' },
  { id: 3, name: 'Saltimbocca alla romana', category: 'Mains', price: 19, cost: 7.4, profit_margin: 61.1, orders_last_30_days: 164, rating: 4.5, description: 'Veal, sage, prosciutto' },
  { id: 4, name: 'Carciofi alla giudia', category: 'Starters', price: 9, cost: 2.6, profit_margin: 71.1, orders_last_30_days: 231, rating: 4.6, description: 'Fried artichoke' },
  { id: 5, name: 'Supplì al telefono', category: 'Starters', price: 6, cost: 1.4, profit_margin: 76.7, orders_last_30_days: 297, rating: 4.4, description: 'Rice croquette, mozzarella' },
  { id: 6, name: 'Abbacchio scottadito', category: 'Mains', price: 22, cost: 11.8, profit_margin: 46.4, orders_last_30_days: 96, rating: 4.2, description: 'Grilled lamb chops' },
  { id: 7, name: 'Tiramisù', category: 'Desserts', price: 7, cost: 1.9, profit_margin: 72.9, orders_last_30_days: 256, rating: 4.9, description: 'House recipe' },
  { id: 8, name: 'Maritozzo con la panna', category: 'Desserts', price: 5, cost: 1.3, profit_margin: 74.0, orders_last_30_days: 118, rating: 4.6, description: 'Sweet bun, whipped cream' },
  { id: 9, name: 'Cesanese del Piglio (glass)', category: 'Drinks', price: 8, cost: 2.4, profit_margin: 70.0, orders_last_30_days: 203, rating: 4.5, description: 'Local red' },
];

function bookings() {
  const today = isoDay(0);
  const tomorrow = isoDay(1);
  return [
    { id: 11, customer_name: 'Giulia R.', date: today, time_slot: '19:30', party_size: 4, table_number: 7, status: 'confirmed', notes: 'Birthday, one gluten-free', source: 'menu_sms' },
    { id: 12, customer_name: 'Tom & Sarah', date: today, time_slot: '20:00', party_size: 2, table_number: 3, status: 'confirmed', notes: 'Window table if possible' },
    { id: 13, customer_name: 'Marco B.', date: today, time_slot: '20:30', party_size: 6, table_number: 12, status: 'confirmed', notes: '' },
    { id: 14, customer_name: 'Famiglia Conti', date: today, time_slot: '13:00', party_size: 5, table_number: 9, status: 'completed', notes: '' },
    { id: 15, customer_name: 'Lena K.', date: today, time_slot: '21:15', party_size: 2, table_number: 4, status: 'confirmed', notes: 'Anniversary' },
    { id: 16, customer_name: 'Paolo D.', date: tomorrow, time_slot: '19:00', party_size: 3, table_number: null, status: 'confirmed', notes: '' },
    { id: 17, customer_name: 'Hannah W.', date: tomorrow, time_slot: '20:45', party_size: 2, table_number: null, status: 'cancelled', notes: '' },
  ];
}

const REVIEWS = [
  { id: 21, customer_name: 'Chiara', menu_item: 'Cacio e pepe', rating: 5, comment: 'Creamy, peppery, perfect. Best we had in Rome this week.', sentiment_label: 'positive', sentiment_score: 0.93 },
  { id: 22, customer_name: 'David', menu_item: 'Abbacchio scottadito', rating: 3, comment: 'Lamb was tasty but we waited 40 minutes on a Saturday.', sentiment_label: 'neutral', sentiment_score: 0.08 },
  { id: 23, customer_name: 'Anna', menu_item: 'Tiramisù', rating: 5, comment: 'The tiramisù alone is worth the trip. Lovely staff.', sentiment_label: 'positive', sentiment_score: 0.89 },
  { id: 24, customer_name: 'Luca', menu_item: 'Carbonara', rating: 2, comment: 'A bit salty tonight and the room was loud.', sentiment_label: 'negative', sentiment_score: -0.46 },
  { id: 25, customer_name: 'Emma', menu_item: 'Carciofi alla giudia', rating: 4, comment: 'Crispy artichokes, friendly service, fair prices.', sentiment_label: 'positive', sentiment_score: 0.71 },
];

const STAFF = [
  { id: 31, name: 'Francesca', role: 'manager', shift: 'evening', rating: 4.8, punctuality_score: 98, orders_handled: 0, notes: '' },
  { id: 32, name: 'Davide', role: 'chef', shift: 'evening', rating: 4.7, punctuality_score: 95, orders_handled: 0, notes: 'Pasta station lead' },
  { id: 33, name: 'Sofia', role: 'server', shift: 'evening', rating: 4.6, punctuality_score: 92, orders_handled: 318, notes: '' },
  { id: 34, name: 'Matteo', role: 'server', shift: 'lunch', rating: 3.9, punctuality_score: 81, orders_handled: 204, notes: '' },
  { id: 35, name: 'Elena', role: 'bartender', shift: 'evening', rating: 4.4, punctuality_score: 90, orders_handled: 156, notes: '' },
];

const ROUTES = [
  ['GET', /^\/api\/auth\/me$/, () => USER],
  ['GET', /^\/api\/menu\/stats$/, () => ({ total_revenue: 48620, total_orders: 2165, avg_order_value: 22.46, avg_profit_margin: 69.4, avg_rating: 4.6, top_item: 'Cacio e pepe' })],
  ['GET', /^\/api\/menu(\?.*)?$/, () => MENU],
  ['GET', /^\/api\/billing\/restaurant\/status$/, () => ({ billing_configured: true, subscription_status: 'active', is_pro: true })],
  ['GET', /^\/api\/restaurant\/command-center$/, () => ({
    greeting: 'Busy evening ahead',
    restaurant_name: USER.restaurant_name,
    yesterday: { has_data: true, revenue: 3140, profit: 1180 },
    rating: 4.6,
    reservations_today: 18,
    covers_today: 61,
    predicted_revenue_today: 3420,
    inventory_alerts: 2,
    staff_shortages: 1,
    recommendations: 3,
  })],
  ['GET', /^\/api\/restaurant\/health-score$/, () => ({
    overall: 82,
    band: 'good',
    dimensions: {
      financial: { status: 'ok', score: 78 },
      operations: { status: 'ok', score: 85 },
      customer: { status: 'ok', score: 91 },
      staff: { status: 'ok', score: 74 },
      marketing: { status: 'ok', score: 66 },
    },
  })],
  ['GET', /^\/api\/restaurant\/forecast\/reservations$/, () => ({ has_data: true, predicted_covers: 74, expected_revenue: 3860 })],
  ['GET', /^\/api\/restaurant\/forecast\/inventory$/, () => ({ reorder_soon: [{ item: 'Guanciale' }, { item: 'Pecorino romano' }] })],
  ['GET', /^\/api\/restaurant\/digital-twin$/, () => ({ headline: 'Friday dinner will run about 15% above a normal Friday' })],
  ['GET', /^\/api\/restaurant\/action-plan$/, () => ({ actions: [
    { kind: 'menu', severity: 'high', icon: '🍖', title: 'Lamb chops barely break even', body: 'Abbacchio has a 46% margin. A €2 price change or a smaller portion fixes it.', estimated_gain: 420, cta_label: 'Menu', cta_route: '/restaurant/menu' },
    { kind: 'staff', severity: 'medium', icon: '🧑‍🍳', title: 'One server short on Saturday', body: 'Bookings are up 22% on last Saturday. Add a server from 19:00.', estimated_gain: 0, cta_label: 'Staff', cta_route: '/restaurant/staff' },
  ] })],
  ['GET', /^\/api\/restaurant\/trending$/, () => ({ has_data: true, rising: [{ item: 'Carciofi alla giudia', trend: 'up', velocity: 18, momentum: 1.4 }, { item: 'Maritozzo con la panna', trend: 'new', velocity: 11, momentum: 1.9 }], falling: [{ item: 'Abbacchio scottadito', velocity: -7 }] })],
  ['GET', /^\/api\/coaching\/recovered$/, () => null],
  ['GET', /^\/api\/restaurant\/bookings(\?.*)?$/, () => bookings()],
  ['GET', /^\/api\/restaurant\/menu-broadcasts\/stats$/, () => ({ rounds: 0 })],
  ['GET', /^\/api\/reviews$/, () => REVIEWS],
  ['GET', /^\/api\/reviews\/summary$/, () => ({ total_reviews: 128, positive_count: 97, neutral_count: 19, negative_count: 12 })],
  ['GET', /^\/api\/reviews\/themes$/, () => ({
    total_reviews: 128,
    enriched_reviews: 121,
    top_complaints: [{ label: 'wait time', count: 14 }, { label: 'noise', count: 8 }],
    top_praise: [{ label: 'pasta', count: 52 }, { label: 'friendly staff', count: 37 }, { label: 'value', count: 21 }],
    top_themes: [{ label: 'service speed', count: 26 }, { label: 'desserts', count: 19 }],
  })],
  ['GET', /^\/api\/restaurant\/staff$/, () => STAFF],
  ['GET', /^\/api\/restaurant\/staff\/intelligence$/, () => ({
    staffing_suggestion: { direction: 'up', headline: 'Saturday needs one more server', recommendation: 'Forecast is 74 covers. Add a server 19:00 to 23:00.' },
    attrition_risks: [],
    overtime_alerts: [{ id: 32, name: 'Davide', estimated_weekly_hours: 49, recommendation: 'Give the pasta station a second cook on Sunday lunch.' }],
  })],
  ['GET', /^\/api\/(restaurant\/clock|staff)\/status$/, () => ({ on_clock: [31, 32, 33] })],
  ['GET', /^\/api\/restaurant\/predictions$/, () => ({
    window_label: 'Tonight, 19:00 to 23:00',
    day_label: 'Friday · based on the last 8 Fridays',
    top_items: [
      { name: 'Cacio e pepe', category: 'Mains', predicted_orders: 46, predicted_revenue: 644, trend: 'up', confidence: 0.86 },
      { name: 'Carbonara', category: 'Mains', predicted_orders: 41, predicted_revenue: 615, trend: 'stable', confidence: 0.82 },
      { name: 'Tiramisù', category: 'Desserts', predicted_orders: 33, predicted_revenue: 231, trend: 'up', confidence: 0.77 },
      { name: 'Carciofi alla giudia', category: 'Starters', predicted_orders: 27, predicted_revenue: 243, trend: 'up', confidence: 0.71 },
      { name: 'Abbacchio scottadito', category: 'Mains', predicted_orders: 12, predicted_revenue: 264, trend: 'down', confidence: 0.64 },
    ],
  })],
];

/**
 * Answer an API call from fixtures. Writes are acknowledged without doing
 * anything; unknown reads reject so the screen falls back to its own
 * empty/error handling instead of rendering invented shapes.
 */
export async function fixtureRequest(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  if (method !== 'GET') return { ok: true };
  for (const [m, pattern, build] of ROUTES) {
    if (m === method && pattern.test(path)) return build();
  }
  throw new Error(`No screenshot fixture for ${path}`);
}
