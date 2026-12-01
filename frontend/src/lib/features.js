/**
 * Feature switches read at build time.
 *
 * Diner Premium (the €9.99 consumer upgrade) is OFF unless
 * NEXT_PUBLIC_DINER_PREMIUM is set to "true". SavoryMind is sold to
 * restaurants; diners use it free, which is also what Stripe has been told.
 * With the switch off there is no upgrade page, no upgrade link and no way
 * for a diner to reach checkout. The code stays so it can be re-enabled.
 */
export const DINER_PREMIUM_ENABLED = process.env.NEXT_PUBLIC_DINER_PREMIUM === "true";
