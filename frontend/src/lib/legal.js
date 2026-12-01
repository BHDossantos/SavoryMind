/**
 * Single source of truth for the operator facts shown on the legal pages
 * (Terms, Refunds, Privacy) and the site footer, so they can't drift apart.
 *
 * Only facts we can verify go here. The operator name and "Boston, MA &
 * Rome, Italy" match what B&B Global Services publishes on its own site
 * (bnbglobal.net). The legal form and a street address are deliberately NOT
 * included until the owner confirms the ones meant for public display.
 */
export const OPERATOR = {
  name: "B&B Global Services",
  description: "with offices in Boston, Massachusetts (USA) and Rome, Italy",
  email: "hello@savorymind.net",
  privacyEmail: "privacy@savorymind.net",
};

export const LEGAL_UPDATED = "1 December 2026";
