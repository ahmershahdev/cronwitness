import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  use: {
    browserName: "chromium",
    baseURL: "http://127.0.0.1:4467",
    viewport: { width: 1280, height: 900 },
  },
});
