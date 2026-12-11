import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          charts: ["recharts"],
          highlight: ["prism-react-renderer"],
        },
      },
    },
  },
  plugins: [react(), tailwind()],
  server: {
    proxy: { "/api": "http://127.0.0.1:" + (process.env.API_PORT || 8000) },
  },
  test: {
    environment: "jsdom",
    include: ["tests/*.test.tsx"],
    coverage: { include: ["src/**/*.{ts,tsx}"], exclude: ["src/main.tsx"] },
  },
});
