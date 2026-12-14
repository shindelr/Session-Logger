import { defineConfig, devices } from "@playwright/test";
import { TEST_USER } from "./e2e/auth";

// Not the dev ports, so e2e runs alongside ./dev.sh.
const API_PORT = "5002";
const APP_URL = "http://localhost:5174";

export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: APP_URL, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
  webServer: [
    {
      command: "./e2e/backend.sh",
      env: { PORT: API_PORT, TEST_USER: JSON.stringify(TEST_USER) },
      url: `http://localhost:${API_PORT}/health`,
    },
    {
      command: "npx vite --port 5174 --strictPort",
      env: { API_URL: `http://localhost:${API_PORT}` },
      url: APP_URL,
    },
  ],
});
