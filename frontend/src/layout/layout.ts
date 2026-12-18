// Layered layout of one level (ADR-0009): columns by longest-path depth, the main chain
// (longest path) on row 0, other nodes alternating above and below near their predecessor.

export interface Cell {
  column: number;
  row: number;
}

export const COLUMN_WIDTH = 320; // room for the line between stations
export const ROW_HEIGHT = 150;

const num = (id: string) => Number(id.slice(1));
const byId = (a: string, b: string) => num(a) - num(b);

export function layoutLevel(nodes: { id: string; depends_on: string[] }[]): Map<string, Cell> {
  const ids = nodes.map((node) => node.id).sort(byId);
  const inLevel = new Set(ids);
  const deps = new Map(
    nodes.map((node) => [node.id, node.depends_on.filter((d) => inLevel.has(d)).sort(byId)]),
  );

  const column = new Map<string, number>();
  const depth = (id: string): number => {
    const known = column.get(id);
    if (known !== undefined) return known;
    const value = Math.max(-1, ...(deps.get(id) ?? []).map(depth)) + 1; // the domain forbids cycles
    column.set(id, value);
    return value;
  };
  ids.forEach(depth);

  const cells = new Map<string, Cell>();
  const taken = new Set<string>();
  const place = (id: string, row: number) => {
    cells.set(id, { column: column.get(id) ?? 0, row });
    taken.add(`${column.get(id)}:${row}`);
  };

  // main chain: from the deepest node (smallest id on ties) back through the deepest predecessors
  let current = ids.reduce<string | undefined>(
    (best, id) => (best === undefined || depth(id) > depth(best) ? id : best),
    undefined,
  );
  while (current !== undefined) {
    place(current, 0);
    const wanted = depth(current) - 1;
    current = deps.get(current)?.find((d) => depth(d) === wanted);
  }

  const rest = ids.filter((id) => !cells.has(id)).sort((a, b) => depth(a) - depth(b) || byId(a, b));
  for (const id of rest) {
    const first = deps.get(id)?.[0];
    const preferred = first === undefined ? 0 : (cells.get(first)?.row ?? 0);
    for (let distance = 0; ; distance++) {
      const row = [preferred - distance, preferred + distance].find(
        (r) => !taken.has(`${depth(id)}:${r}`),
      );
      if (row !== undefined) {
        place(id, row);
        break;
      }
    }
  }
  return cells;
}
