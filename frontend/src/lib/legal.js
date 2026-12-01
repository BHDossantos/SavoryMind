/**
 * Single source of truth for the operator facts shown on the legal pages
 * (Terms, Refunds, Privacy) and the site footer, so they can't drift apart.
 *
 * Only facts we can verify go here. The operator name and "Boston, MA &
 * Rome, Italy" match what B&B Global Services LLC publishes on its own site
 * (bnbglobal.net). A street address is deliberately NOT included until the
 * owner confirms the one meant for public display.
 */
export const OPERATOR = {
  name: "B&B Global Services LLC",
  description: "a limited liability company with offices in Boston, Massachusetts (USA) and Rome, Italy",
  email: "hello@savorymind.net",
  privacyEmail: "privacy@savorymind.net",
};

export const LEGAL_UPDATED = "1 December 2026";
