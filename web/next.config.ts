import type { NextConfig } from "next";
const config: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  compress: false, // preserve Tutor deltas through the standalone server
  devIndicators: false,
  experimental: { cpus: 2 },
};
export default config;
