import { defineConfig } from '@playwright/test';

const server = (port: number, mode: 'fresh' | 'ready', script = '') => ({
  command: `node e2e/serve.mjs ${port} ${mode} ${script}`.trim(),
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
    // chat specs consume one scripted LLM conversation in order, on their own server
    { name: 'chat', testMatch: /chat\.spec\.ts/, use: { baseURL: 'http://127.0.0.1:8803' } },
    // the wiki 08 flows start from onboarding: a fresh server with its own script
    { name: 'flows', testMatch: /flows\.spec\.ts/, use: { baseURL: 'http://127.0.0.1:8804' } },
    {
      name: 'ready',
      testIgnore: /(onboarding|chat|flows)\.spec\.ts/,
      use: { baseURL: 'http://127.0.0.1:8802' },
    },
    // N11: the same specs on Firefox and WebKit (chat, flows and onboarding consume their server's state once)
    ...(['firefox', 'webkit'] as const).map((browserName) => ({
      name: `ready-${browserName}`,
      testIgnore: /(onboarding|chat|flows)\.spec\.ts/,
      use: { baseURL: 'http://127.0.0.1:8802', browserName },
    })),
  ],
  webServer: [
    server(8801, 'fresh'),
    server(8802, 'ready'),
    server(8803, 'ready', 'e2e/llm-chat.json'),
    server(8804, 'fresh', 'e2e/llm-flows.json'),
  ],
});
