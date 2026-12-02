import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    const apiBaseUrl = process.env.API_BASE_URL ?? "http://127.0.0.1:8000";
    return [{
      source: "/api/v1/:path*",
      destination: `${apiBaseUrl}/api/v1/:path*`,
    }];
  },
};

export default nextConfig;
