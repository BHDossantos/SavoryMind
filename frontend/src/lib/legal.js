/**
 * Single source of truth for the operator facts shown on the legal pages
 * (Terms, Refunds, Privacy) and the site footer, so they can't drift apart.
 *
 * Operator facts confirmed by the owner on 1 Dec 2026: primary base Boston,
 * Massachusetts, USA; secondary base Rome, Italy; registered business
 * address 21 Emerson Lane, Hollis, New Hampshire, USA. Legal form is
 * deliberately not stated.
 */
export const OPERATOR = {
  name: "B&B Global Services",
  description: "based in Boston, Massachusetts, USA (primary) and Rome, Italy (secondary)",
  registeredAddress: "21 Emerson Lane, Hollis, New Hampshire, USA",
  email: "hello@savorymind.net",
  privacyEmail: "privacy@savorymind.net",
};

export const LEGAL_UPDATED = "1 December 2026";
