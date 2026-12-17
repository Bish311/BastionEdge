import type { NextConfig } from "next";

const demo = process.env.NEXT_PUBLIC_DEMO_MODE === "1";

const nextConfig: NextConfig = {
  // Vercel and `next start` do not use standalone output.
  output: demo ? undefined : "standalone",
  ...(demo
    ? { outputFileTracingIncludes: { "/**": ["./public/demo-data/**/*"] } }
    : {}),
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
