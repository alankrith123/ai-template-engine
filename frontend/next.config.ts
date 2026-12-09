import path from "node:path";
import type { NextConfig } from "next";

// The browser talks only to Next.js; /api/* is proxied to the FastAPI backend,
// so no CORS setup is needed and the backend URL stays server-side.
const backendUrl = process.env.BACKEND_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  // Pin the project root so a stray lockfile in a parent folder is never picked up.
  turbopack: { root: path.resolve(__dirname) },
  outputFileTracingRoot: path.resolve(__dirname),
  poweredByHeader: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backendUrl}/api/:path*` }];
  },
};

export default nextConfig;
