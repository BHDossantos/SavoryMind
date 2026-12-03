/** @type {import('next').NextConfig} */
// Baseline security headers. X-Frame-Options is left off the public booking
// pages (/r/...) in case a restaurant shows its booking page inside its own
// website; every other page refuses to be framed by another site.
const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  // Geolocation is used by onboarding, Discover and bookings; camera stays allowed
  // for the menu photo upload (same origin only).
  { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=(self)" },
];

const nextConfig = {
  reactStrictMode: true,
  async headers() {
    return [
      { source: "/:path*", headers: securityHeaders },
      {
        source: "/((?!r/).*)",
        headers: [{ key: "X-Frame-Options", value: "SAMEORIGIN" }],
      },
    ];
  },
  // NB: no `output: "standalone"`. The service runs `next start` (Render Node
  // runtime and our Dockerfile both do), which is the fully-supported path and
  // serves static assets itself. Standalone output only suits running
  // `node .next/standalone/server.js` and otherwise causes a boot mismatch.
  async rewrites() {
    // Proxy /backend/* to the API. Only emit the rewrite when BACKEND_URL is a
    // valid absolute http(s) URL — a missing or malformed value (e.g. a secret
    // pasted into the wrong env field) must NOT fail the production build.
    const backendUrl = process.env.BACKEND_URL || "http://localhost:8000";
    if (!/^https?:\/\//.test(backendUrl)) {
      console.warn(
        `[next.config] Ignoring /backend proxy rewrite: BACKEND_URL is not a valid http(s) URL (got: "${backendUrl}").`
      );
      return [];
    }
    return [
      {
        source: "/backend/:path*",
        destination: `${backendUrl}/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
