import {
  Handle,
  Position,
  ReactFlow,
  useEdgesState,
  useNodesState,
  useReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { Check, ChevronRight, PanelRight, TriangleAlert } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import type { NodeView, PlanNode, ProjectView } from '../../api/types';
import { useT } from '../../i18n/i18n';
import { COLUMN_WIDTH, ROW_HEIGHT, layoutLevel } from '../../layout/layout';
import { EffortBadge } from '../../ui/EffortBadge';
import { ProgressBar } from '../../ui/ProgressBar';
import { StatusIcon } from '../../ui/StatusIcon';

export interface GraphActions {
  onZoom: (id: string) => void;
  onOpen: (id: string) => void;
  onToggle: (id: string) => void;
  onConnect: (source: string, target: string) => void;
  onDeleteNode: (id: string) => void;
  onDeleteEdges: (edges: { source: string; target: string }[]) => void;
}

type PlanNodeData = { node: PlanNode; info: NodeView; actions: GraphActions; inner: boolean };
type GhostData = { node: PlanNode };
type TerminusData = { text: string };
type FlowNode =
  | Node<PlanNodeData, 'plan'>
  | Node<GhostData, 'ghost'>
  | Node<TerminusData, 'terminus'>;

/** The one authored moment: a station filling when completed, the marker arriving at the next stop. */
function useMoment(status: NodeView['status']) {
  const [shown, setShown] = useState(status);
  const [moment, setMoment] = useState<'filled' | 'arrived' | null>(null);
  if (shown !== status) {
    setShown(status);
    setMoment(status === 'completed' ? 'filled' : status === 'ready' ? 'arrived' : null);
  }
  return [moment, () => setMoment(null)] as const;
}

function Marker({ marker }: { marker: NodeView['marker'] }) {
  const t = useT();
  return marker ? <span className={`marker marker-${marker}`}>{t(`marker.${marker}`)}</span> : null;
}

function PlanNodeBox({ data }: NodeProps<Node<PlanNodeData, 'plan'>>) {
  const t = useT();
  const { node, info, actions, inner } = data;
  const composite = info.kind === 'composite';
  const [moment, clearMoment] = useMoment(info.status);
  const classes = [
    'plan-node',
    `is-${info.status}`,
    composite ? 'is-composite' : 'is-activity',
    info.marker ? `has-marker marker-${info.marker}` : '',
    inner ? 'on-inner' : 'on-top',
  ];
  return (
    <div className={classes.join(' ')}>
      <Handle type="target" position={Position.Left} />
      {/* the station on the line: hollow when waiting, signal yellow when ready, filled when done */}
      <span
        className={`station ${composite ? 'is-interchange' : ''} ${moment ? `moment-${moment}` : ''}`}
        aria-hidden="true"
        onAnimationEnd={clearMoment}
      >
        {info.status === 'completed' && <Check size={12} strokeWidth={3.5} />}
      </span>
      <div className="plan-node-head">
        <div className="plan-node-title">{node.title}</div>
        <Marker marker={info.marker} />
      </div>
      {composite ? (
        <>
          <ProgressBar progress={info.progress} label={t('progress.label')} tone="inner" />
          <span className="plan-node-buttons">
            <button
              type="button"
              className="nodrag small"
              aria-label={t('graph.open', { title: node.title })}
              onClick={(e) => {
                e.stopPropagation();
                actions.onZoom(node.id);
              }}
            >
              {t('graph.zoom_in')}
              <ChevronRight size={14} aria-hidden="true" />
            </button>
            <button
              type="button"
              className="nodrag small quiet"
              aria-label={t('graph.details_of', { title: node.title })}
              onClick={(e) => {
                e.stopPropagation();
                actions.onOpen(node.id);
              }}
            >
              <PanelRight size={14} aria-hidden="true" />
              {t('graph.details')}
            </button>
          </span>
        </>
      ) : (
        <>
          <span className="plan-node-meta">
            <StatusIcon status={info.status} />
            <EffortBadge effort={node.effort} />
          </span>
          {!node.done_when.trim() && (
            <span className="plan-node-warning">
              <TriangleAlert size={13} aria-hidden="true" />
              {t('node.not_verifiable')}
            </span>
          )}
        </>
      )}
      <Handle type="source" position={Position.Right} />
    </div>
  );
}

/** A node deleted in the draft, shown dashed until save (UI 11 § Node appearance). */
function GhostBox({ data }: NodeProps<Node<GhostData, 'ghost'>>) {
  return (
    <div className="plan-node is-ghost">
      <div className="plan-node-title">{data.node.title}</div>
      <Marker marker="deleted" />
    </div>
  );
}

/** The end of the top-level line, named after the goal. Not a station: nothing to do there. */
function TerminusBox({ data }: NodeProps<Node<TerminusData, 'terminus'>>) {
  const t = useT();
  return (
    <div className="terminus">
      <Handle type="target" position={Position.Left} isConnectable={false} />
      <span className="terminus-bar" aria-hidden="true" />
      <div>
        <span className="terminus-label">{t('graph.goal')}</span>
        <p className="terminus-text">{data.text}</p>
      </div>
    </div>
  );
}

const NODE_TYPES = { plan: PlanNodeBox, ghost: GhostBox, terminus: TerminusBox };

/** Refit when the level gains or loses nodes, so a new station never lands off-screen. */
function FitWhenCountChanges({ count }: { count: number }) {
  const { fitView } = useReactFlow();
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false; // the initial fit is the fitView prop's job
      return;
    }
    const frame = requestAnimationFrame(() => void fitView({ maxZoom: 1, duration: 200 }));
    return () => cancelAnimationFrame(frame);
  }, [count, fitView]);
  return null;
}
const TERMINUS = '__terminus';

function buildLevel(view: ProjectView, parent: string | null, actions: GraphActions) {
  const level = view.project.nodes.filter((n) => n.parent_id === parent && view.nodes[n.id]);
  const ghosts = view.ghosts.filter((n) => n.parent_id === parent);
  const cells = layoutLevel([...level, ...ghosts]);
  const at = (id: string) => {
    const cell = cells.get(id) ?? { column: 0, row: 0 };
    return { x: cell.column * COLUMN_WIDTH, y: cell.row * ROW_HEIGHT };
  };
  const nodes: FlowNode[] = [
    ...level.map(
      (n): FlowNode => ({
        id: n.id,
        type: 'plan',
        position: at(n.id),
        data: { node: n, info: view.nodes[n.id] as NodeView, actions, inner: parent !== null },
      }),
    ),
    ...ghosts.map(
      (n): FlowNode => ({
        id: n.id,
        type: 'ghost',
        position: at(n.id),
        data: { node: n },
        selectable: false,
        focusable: false,
        connectable: false,
      }),
    ),
  ]
    // DOM order = tab order: by column, then row (UI 11 § Keyboard)
    .sort((a, b) => a.position.x - b.position.x || a.position.y - b.position.y);
  // the main chain is drawn as the thick line; branches are thinner (ADR-0009, DESIGN.md)
  const onMain = (id: string) => cells.get(id)?.row === 0;
  const edges: Edge[] = level.flatMap((n) =>
    n.depends_on.map((dep) => ({
      id: `${dep}->${n.id}`,
      source: dep,
      target: n.id,
      type: 'smoothstep',
      pathOptions: { borderRadius: 18 },
      className: onMain(dep) && onMain(n.id) ? 'is-main' : 'is-branch',
    })),
  );
  // the main chain ends at the goal: a terminus after its last station (top level only)
  const last = level
    .filter((n) => cells.get(n.id)?.row === 0)
    .sort((a, b) => (cells.get(b.id)?.column ?? 0) - (cells.get(a.id)?.column ?? 0))[0];
  if (parent === null && last) {
    const end = at(last.id);
    // after every cell of the centre row, ghosts of deleted stations included
    const lastColumn = Math.max(...[...cells.values()].filter((c) => c.row === 0).map((c) => c.column));
    nodes.push({
      id: TERMINUS,
      type: 'terminus',
      position: { x: (lastColumn + 1) * COLUMN_WIDTH, y: end.y },
      data: { text: view.project.goal.trim() || view.project.title },
      selectable: false,
      focusable: false,
      draggable: false,
      deletable: false,
    });
    edges.push({
      id: `${last.id}->${TERMINUS}`,
      source: last.id,
      target: TERMINUS,
      type: 'straight', // same row: a straight run into the terminus bar
      className: 'is-main is-terminus',
      selectable: false,
      deletable: false,
    });
  }
  return { nodes, edges };
}

export function Graph(props: { view: ProjectView; parent: string | null; actions: GraphActions }) {
  const { view, parent, actions } = props;
  const level = useMemo(() => buildLevel(view, parent, actions), [view, parent, actions]);
  const [nodes, setNodes, onNodesChange] = useNodesState<FlowNode>(level.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(level.edges);
  useEffect(() => {
    setNodes(level.nodes);
    setEdges(level.edges);
  }, [level, setNodes, setEdges]);

  // keyboard on a focused node (UI 11 § Keyboard): Enter opens, Space ticks, Delete removes
  const onKeyDown = (e: React.KeyboardEvent) => {
    const target = e.target as HTMLElement;
    const node = nodes.find((n) => n.id === target.dataset.id);
    if (!node || node.type !== 'plan' || !target.classList.contains('react-flow__node')) return;
    const composite = node.data.info.kind === 'composite';
    if (e.key === 'Enter') actions[composite ? 'onZoom' : 'onOpen'](node.id);
    else if (e.key === ' ' && !composite) actions.onToggle(node.id);
    else if (e.key === 'Delete' || e.key === 'Backspace') actions.onDeleteNode(node.id);
    else return;
    e.preventDefault();
    e.stopPropagation();
  };

  return (
    <ReactFlow
      className={parent === null ? 'level-top' : 'level-inner'}
      onKeyDownCapture={onKeyDown}
      nodes={nodes}
      edges={edges}
      nodeTypes={NODE_TYPES}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      onNodeClick={(_, node) => {
        if (node.type !== 'plan') return;
        if (node.data.info.kind === 'composite') actions.onZoom(node.id);
        else actions.onOpen(node.id);
      }}
      onConnect={(c) => actions.onConnect(c.source, c.target)}
      deleteKeyCode={['Delete', 'Backspace']}
      onBeforeDelete={async ({ nodes: deleted, edges: removed }) => {
        // every change goes through the server as a change set; React Flow deletes nothing itself
        const first = deleted.find((n) => n.type === 'plan');
        if (first) actions.onDeleteNode(first.id);
        else actions.onDeleteEdges(removed.map((e) => ({ source: e.source, target: e.target })));
        return false;
      }}
      nodesDraggable={false}
      fitView
      fitViewOptions={{ maxZoom: 1 }}
      proOptions={{ hideAttribution: true }}
    >
      <FitWhenCountChanges count={level.nodes.length} />
    </ReactFlow>
  );
}
