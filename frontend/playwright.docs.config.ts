// Regenerates the README screenshots from the real app: `npx playwright test -c playwright.docs.config.ts`
// (after `npm run build`). Demo content only: a scripted assistant and synthetic projects.
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: 'docs-shots',
  workers: 1,
  timeout: 60_000,
  use: { baseURL: 'http://127.0.0.1:8811', locale: 'en-US', viewport: { width: 1440, height: 900 } },
  webServer: {
    command: 'node e2e/serve.mjs 8811 ready docs-shots/llm-demo.json',
    url: 'http://127.0.0.1:8811/api/settings',
    reuseExistingServer: false,
  },
});
