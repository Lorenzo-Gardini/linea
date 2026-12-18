// Starts a throwaway Planner server for Playwright: temporary settings and folders, scripted LLM.
// usage: node e2e/serve.mjs <port> <fresh|ready> [llm-script.json]
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const [port, mode, script = 'e2e/llm-ping.json'] = process.argv.slice(2);
const dir = mkdtempSync(join(tmpdir(), `planner-e2e-${mode}-`));
const args = ['run', 'planner', '--no-browser', '--port', port];
if (mode === 'ready') {
  mkdirSync(join(dir, 'projects'));
  args.push('--projects-dir', join(dir, 'projects'));
}
const keep = ([name]) =>
  !(name.startsWith('PLANNER_') || name.endsWith('_API_KEY')); // never send real keys from e2e
const env = {
  ...Object.fromEntries(Object.entries(process.env).filter(keep)),
  PLANNER_CONFIG: join(dir, 'settings.json'),
  PLANNER_FAKE_LLM: resolve(script),
};
const child = spawn('uv', args, { cwd: resolve('..'), env, stdio: 'inherit' });
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => child.kill(signal));
child.on('exit', (code) => {
  rmSync(dir, { recursive: true, force: true }); // temporary settings and projects
  process.exit(code ?? 0);
});
