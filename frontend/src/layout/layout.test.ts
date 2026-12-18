import { describe, expect, it } from 'vitest';
import { layoutLevel } from './layout';

const n = (id: string, ...depends_on: string[]) => ({ id, depends_on });

describe('layoutLevel', () => {
  it('puts a chain on the central row, one column per step', () => {
    const cells = layoutLevel([n('n1'), n('n2', 'n1'), n('n3', 'n2')]);
    expect(cells.get('n1')).toEqual({ column: 0, row: 0 });
    expect(cells.get('n2')).toEqual({ column: 1, row: 0 });
    expect(cells.get('n3')).toEqual({ column: 2, row: 0 });
  });

  it('puts a parallel branch above the main chain, then below', () => {
    const cells = layoutLevel([
      n('n1'),
      n('n2', 'n1'),
      n('n3', 'n1'),
      n('n5', 'n1'),
      n('n4', 'n2', 'n3', 'n5'),
    ]);
    expect(cells.get('n2')).toEqual({ column: 1, row: 0 });
    expect(cells.get('n3')).toEqual({ column: 1, row: -1 });
    expect(cells.get('n5')).toEqual({ column: 1, row: 1 });
    expect(cells.get('n4')).toEqual({ column: 2, row: 0 });
  });

  it('breaks ties by numeric id', () => {
    const cells = layoutLevel([n('n10'), n('n2')]);
    expect(cells.get('n2')).toEqual({ column: 0, row: 0 });
    expect(cells.get('n10')).toEqual({ column: 0, row: -1 });
  });

  it('uses the longest path, not the first one', () => {
    const cells = layoutLevel([n('n1'), n('n2'), n('n3', 'n2'), n('n4', 'n1', 'n3')]);
    expect(cells.get('n2')?.row).toBe(0);
    expect(cells.get('n3')).toEqual({ column: 1, row: 0 });
    expect(cells.get('n4')).toEqual({ column: 2, row: 0 });
    expect(cells.get('n1')).toEqual({ column: 0, row: -1 });
  });

  it('keeps a node close to its predecessor', () => {
    const cells = layoutLevel([n('n1'), n('n2', 'n1'), n('n3', 'n2'), n('n4', 'n1'), n('n5', 'n4')]);
    expect(cells.get('n4')).toEqual({ column: 1, row: -1 });
    expect(cells.get('n5')).toEqual({ column: 2, row: -1 });
  });

  it('is deterministic for shuffled input and ignores links outside the level', () => {
    const nodes = [n('n1'), n('n2', 'n1', 'n99'), n('n3', 'n1'), n('n4', 'n2')];
    const a = layoutLevel(nodes);
    const b = layoutLevel([...nodes].reverse());
    expect([...b.entries()].sort()).toEqual([...a.entries()].sort());
    expect(a.get('n2')).toEqual({ column: 1, row: 0 });
  });

  it('handles an empty level', () => {
    expect(layoutLevel([]).size).toBe(0);
  });
});
