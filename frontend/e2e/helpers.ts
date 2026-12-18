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
