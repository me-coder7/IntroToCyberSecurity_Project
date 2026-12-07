import { defineConfig } from '@playwright/test';
import path from 'node:path';
import { randomBytes } from 'node:crypto';
const database = process.env.V2_E2E_DATABASE || path.resolve('../backend/tests/runtime', `browser-${Date.now()}.db`);
process.env.V2_E2E_DATABASE = database;
// Failure snapshots could persist the one-time recovery key shown by the UI.
process.env.PLAYWRIGHT_NO_COPY_PROMPT = '1';
process.env.V2_OTP_PROVIDER = 'development';
process.env.V2_SMS_FACTOR_KEY = randomBytes(32).toString('base64url');
const backendPort = Number(process.env.V2_E2E_BACKEND_PORT || 8003);
const frontendPort = Number(process.env.V2_E2E_FRONTEND_PORT || 5175);
const origin = `http://localhost:${frontendPort}`;
process.env.V2_ORIGIN = origin;
export default defineConfig({
  testDir: './e2e', timeout: 120000, workers: 1, reporter: 'list',
  use: { baseURL: origin, channel: 'chrome', headless: true, trace: 'off', screenshot: 'off', video: 'off' },
  webServer: [
    { command: 'python ../backend/run.py', url: `http://127.0.0.1:${backendPort}/api/health`, reuseExistingServer: false, env: { V2_DATABASE: database, V2_PORT:String(backendPort), V2_ORIGIN:origin, V2_RP_ID:'localhost', V2_OTP_PROVIDER:'development', V2_SMS_FACTOR_KEY:process.env.V2_SMS_FACTOR_KEY } },
    { command: `node node_modules/vite/bin/vite.js --host 127.0.0.1 --port ${frontendPort} --strictPort`, url:origin, reuseExistingServer:false, env:{V2_API_TARGET:`http://127.0.0.1:${backendPort}`} },
  ],
});
