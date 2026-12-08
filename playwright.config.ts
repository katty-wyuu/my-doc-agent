import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:5174",
    browserName: "chromium",
    channel: "chrome",
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command:
        "PYTHONPATH=backend backend/.venv/bin/python -m uvicorn server:app --app-dir tests/e2e --host 127.0.0.1 --port 8001",
      url: "http://127.0.0.1:8001/api/health",
      reuseExistingServer: process.env.PW_REUSE_TEST_SERVERS === "1",
      timeout: 120000,
    },
    {
      command:
        "API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev -w frontend -- --port 5174 --strictPort",
      url: "http://127.0.0.1:5174",
      reuseExistingServer: process.env.PW_REUSE_TEST_SERVERS === "1",
      timeout: 120000,
    },
  ],
});
