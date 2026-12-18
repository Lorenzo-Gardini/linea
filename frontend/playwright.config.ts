import { defineConfig } from '@playwright/test';

const server = (port: number, mode: 'fresh' | 'ready') => ({
  command: `node e2e/serve.mjs ${port} ${mode}`,
  url: `http://127.0.0.1:${port}/api/settings`,
  reuseExistingServer: false,
  timeout: 30_000,
});

export default defineConfig({
  testDir: 'e2e',
  workers: 1,
  fullyParallel: false,
  use: { locale: 'en-US', trace: 'retain-on-failure' },
  projects: [
    // onboarding needs a server with no projects folder; everything else shares one with a folder
    { name: 'fresh', testMatch: /onboarding\.spec\.ts/, use: { baseURL: 'http://127.0.0.1:8801' } },
    { name: 'ready', testIgnore: /onboarding\.spec\.ts/, use: { baseURL: 'http://127.0.0.1:8802' } },
  ],
  webServer: [server(8801, 'fresh'), server(8802, 'ready')],
});
