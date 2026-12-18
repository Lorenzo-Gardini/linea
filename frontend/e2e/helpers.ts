import type { APIRequestContext } from '@playwright/test';

export const HEADERS = { 'X-Planner': '1' };

/** Creates a project through the API, applies operations and saves it; returns its id. */
export async function savedProject(
  request: APIRequestContext,
  title: string,
  operations: unknown[] = [],
): Promise<string> {
  const view = await (await request.post('/api/projects', { headers: HEADERS, data: { title } })).json();
  const id: string = view.project.id;
  if (operations.length) {
    await request.post(`/api/projects/${id}/changes`, { headers: HEADERS, data: { operations } });
  }
  await request.post(`/api/projects/${id}/save`, { headers: HEADERS });
  return id;
}

/** Get ready → Training (Run 3 km → Run 5 km) → Race */
export const TRAINING_PLAN = [
  { op: 'add_node', node: { id: 'n1', title: 'Get ready', done_when: 'Shoes bought' } },
  { op: 'add_node', node: { id: 'n2', title: 'Training', depends_on: ['n1'] } },
  { op: 'add_node', node: { id: 'n3', parent_id: 'n2', title: 'Run 3 km', done_when: '3 km run' } },
  {
    op: 'add_node',
    node: { id: 'n4', parent_id: 'n2', title: 'Run 5 km', done_when: '5 km', depends_on: ['n3'] },
  },
  { op: 'add_node', node: { id: 'n5', title: 'Race', effort: 'high', depends_on: ['n2'] } },
];

export async function projectFile(request: APIRequestContext, id: string): Promise<string> {
  const settings = await (await request.get('/api/settings')).json();
  return `${settings.projects_dir.value}/${id}.json`;
}
