import { defineConfig } from "@playwright/test";
export default defineConfig({
 testDir: "./e2e",
 use: { baseURL: "http://localhost:5173", browserName: "chromium", trace: "retain-on-failure", screenshot: "only-on-failure" },
 webServer: [
  { command: "cd ../backend && alembic upgrade head && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000", url: "http://localhost:8000/ready", timeout: 120000 },
  { command: "npm run dev -- --host localhost", url: "http://localhost:5173", timeout: 120000 }
 ],
 timeout: 60000
});
