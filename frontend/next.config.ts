import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Android packaging only. Keep standalone lint and TypeScript checks intact.
  eslint: { ignoreDuringBuilds: process.env.ANDROID_EXPORT === "1" },
  output: "export",
  images: { unoptimized: true },
  trailingSlash: true,
};

export default nextConfig;


