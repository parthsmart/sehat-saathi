import type { NextConfig } from "next";

// `npm run build:android` produces a static export in out/ for Capacitor.
// The normal web build (`npm run build` / `npm start`) stays a regular Next app.
const androidExport =
  process.env.npm_lifecycle_event === "build:android" || process.env.ANDROID_EXPORT === "1";

const nextConfig: NextConfig = androidExport
  ? { output: "export", images: { unoptimized: true }, trailingSlash: true, env: { NEXT_PUBLIC_ANDROID: "1" } }
  : {};

export default nextConfig;
