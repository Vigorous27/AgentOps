import { defineConfig } from "@playwright/test";
const win = process.platform === "win32";
const python = win ? ".venv\\Scripts\\python.exe" : "python";
export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 45000,
  use: {
    baseURL: process.env.COMPOSE_TEST || "http://localhost:18517",
    channel: win ? "chrome" : undefined,
  },
  projects: [
    { name: "desktop", use: { viewport: { width: 1440, height: 950 } } },
    {
      name: "mobile",
      use: { viewport: { width: 390, height: 844 }, isMobile: true },
    },
  ],
  webServer: process.env.COMPOSE_TEST
    ? undefined
    : [
        {
          cwd: "../backend",
          command:
            python +
            " -m alembic upgrade head && " +
            python +
            " -m uvicorn app.main:app --port 18347",
          url: "http://127.0.0.1:18347/ready",
          env: {
            APP_ORIGIN: "http://localhost:18517",
            HTTPS_ONLY: "0",
            DEMO_ONLY: "1",
            DATABASE_URL: "sqlite:///e2e.db",
          },
        },
        {
          env: { API_PORT: "18347" },
          command: "npm run dev -- --strictPort --port 18517",
          url: "http://localhost:18517",
        },
      ],
});
