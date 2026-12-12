import { Html, Head, Main, NextScript } from "next/document";

/**
 * Custom Document — server-rendered defaults that every page gets.
 *
 * Open Graph: only the shared card IMAGE lives here. Public pages render
 * their own og:title / og:description through next/head (_app.js no longer
 * gates public routes behind the auth spinner), so a site-wide English
 * title/description here used to sit next to the page's own tags and made
 * Italian restaurant pages unfurl as the consumer "Tell us how you feel"
 * card on WhatsApp, Slack and LinkedIn. Pages without their own og:title
 * fall back to their <title>, which every public page sets.
 *
 * <html lang>: the Italian marketing pages declare "it" so screen readers
 * pronounce them correctly and search engines read the right language;
 * everything else keeps "en" (the app itself switches language at runtime).
 */
const OG_IMAGE = "https://savorymind.net/api/og/wedge";

// Public pages whose copy is hardcoded in Italian (MarketingShell lang="it").
const ITALIAN_PAGES = new Set([
  "/",
  "/pricing",
  "/ristoranti",
  "/come-funziona",
  "/calcolatore-spreco",
  "/ridurre-lo-spreco",
  "/case-studies",
  "/contatti",
  "/per-chi-ama-il-cibo",
]);

export default function Document(props) {
  const page = props?.__NEXT_DATA__?.page;
  const lang = ITALIAN_PAGES.has(page) ? "it" : "en";
  return (
    <Html lang={lang}>
      <Head>
        {/* Explicit mobile viewport — don't rely on the framework default,
            so phone rendering stays correct even if a page overrides <Head>. */}
        <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
        {/* Editorial type system: Fraunces (warm display serif) + Inter (UI sans) */}
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400..900;1,9..144,400..600&family=Inter:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
        <meta property="og:type" content="website" />
        <meta property="og:site_name" content="SavoryMind" />
        <meta property="og:image" content={OG_IMAGE} />
        <meta name="twitter:card" content="summary_large_image" />
        <meta name="twitter:image" content={OG_IMAGE} />
      </Head>
      <body>
        <Main />
        <NextScript />
      </body>
    </Html>
  );
}
