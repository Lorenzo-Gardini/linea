import {
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  useEdgesState,
  useNodesState,
  type Edge,
  type Node,
  type NodeProps,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { useEffect, useMemo } from 'react';
import type { NodeView, PlanNode, ProjectView } from '../../api/types';
import { useT } from '../../i18n/i18n';
import { COLUMN_WIDTH, ROW_HEIGHT, layoutLevel } from '../../layout/layout';
import { EffortBadge } from '../../ui/EffortBadge';
import { StatusIcon } from '../../ui/StatusIcon';

export interface GraphActions {
  onZoom: (id: string) => void;
  onOpen: (id: string) => void;
  onToggle: (id: string) => void;
  onConnect: (source: string, target: string) => void;
  onDeleteNode: (id: string) => void;
  onDeleteEdges: (edges: { source: string; target: string }[]) => void;
}

type PlanNodeData = { node: PlanNode; info: NodeView; actions: GraphActions };
type GhostData = { node: PlanNode };
type FlowNode = Node<PlanNodeData, 'plan'> | Node<GhostData, 'ghost'>;

function Marker({ marker }: { marker: NodeView['marker'] }) {
  const t = useT();
  return marker ? <span className={`marker marker-${marker}`}>{t(`marker.${marker}`)}</span> : null;
}

function PlanNodeBox({ data }: NodeProps<Node<PlanNodeData, 'plan'>>) {
  const t = useT();
  const { node, info, actions } = data;
  const composite = info.kind === 'composite';
  const classes = [
    'plan-node',
    `is-${info.status}`,
    composite ? 'is-composite' : 'is-activity',
    info.marker ? `has-marker marker-${info.marker}` : '',
  ];
  return (
    <div className={classes.join(' ')}>
      <Handle type="target" position={Position.Left} />
      <div className="plan-node-title">{node.title}</div>
      <Marker marker={info.marker} />
      {composite ? (
        <>
          <span className="plan-node-progress">
            {info.status === 'completed' && <span aria-hidden="true">✓ </span>}
            {t('progress.summary', { ...info.progress })}
          </span>
          <span className="plan-node-buttons">
            <button
              type="button"
              className="nodrag"
              aria-label={t('graph.open', { title: node.title })}
              onClick={(e) => {
                e.stopPropagation();
                actions.onZoom(node.id);
              }}
            >
              {t('graph.zoom_in')}
            </button>
            <button
              type="button"
              className="nodrag"
              aria-label={t('graph.details_of', { title: node.title })}
              onClick={(e) => {
                e.stopPropagation();
                actions.onOpen(node.id);
              }}
            >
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
              <span aria-hidden="true">⚠ </span>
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

const NODE_TYPES = { plan: PlanNodeBox, ghost: GhostBox };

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
        data: { node: n, info: view.nodes[n.id] as NodeView, actions },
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
  const edges: Edge[] = level.flatMap((n) =>
    n.depends_on.map((dep) => ({
      id: `${dep}->${n.id}`,
      source: dep,
      target: n.id,
      markerEnd: { type: MarkerType.ArrowClosed },
    })),
  );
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
    />
  );
}
