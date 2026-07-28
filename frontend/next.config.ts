import type { NextConfig } from "next";

// Same-origin API proxy: the browser only ever talks to this Next.js origin,
// so Django session cookies stay first-party and no CORS/JWT juggling is
// needed for the web client (see backend/config/settings.py CORS/CSRF setup,
// which stays narrow because production traffic never crosses origins).
const API_ORIGIN = process.env.API_ORIGIN || "http://localhost:8000";

const nextConfig: NextConfig = {
  // Django's APPEND_SLASH always wants a trailing slash; without this, Next's
  // own trailing-slash normalization and Django's redirect fight in a loop.
  skipTrailingSlashRedirect: true,
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${API_ORIGIN}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
