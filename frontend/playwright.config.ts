import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

const currentDirectory = path.resolve(".");
const projectRoot = path.resolve(currentDirectory, "..");
const apiCommand = `${path.join(projectRoot, ".venv/bin/uvicorn")} wealthpilot.api:app --host 127.0.0.1 --port 8000`;
const webCommand = `${process.execPath} node_modules/next/dist/bin/next dev -p 3100`;

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: "http://127.0.0.1:3100",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: apiCommand,
      cwd: projectRoot,
      env: {
        WEALTHPILOT_DATA_DIR: path.join(projectRoot, ".e2e-data"),
        WEALTHPILOT_MODE: "demo",
      },
      url: "http://127.0.0.1:8000/health",
      reuseExistingServer: false,
      timeout: 30_000,
    },
    {
      command: webCommand,
      cwd: currentDirectory,
      env: { NEXT_TELEMETRY_DISABLED: "1" },
      url: "http://127.0.0.1:3100",
      reuseExistingServer: false,
      timeout: 30_000,
    },
  ],
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
