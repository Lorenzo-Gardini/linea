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
}

type PlanNodeData = { node: PlanNode; info: NodeView; actions: GraphActions };
type FlowNode = Node<PlanNodeData, 'plan'>;

function PlanNodeBox({ data }: NodeProps<FlowNode>) {
  const t = useT();
  const { node, info, actions } = data;
  const composite = info.kind === 'composite';
  const classes = ['plan-node', `is-${info.status}`, composite ? 'is-composite' : 'is-activity'];
  return (
    <div className={classes.join(' ')}>
      <Handle type="target" position={Position.Left} />
      <div className="plan-node-title">{node.title}</div>
      {composite ? (
        <>
          <span className="plan-node-progress">
            {info.status === 'completed' && <span aria-hidden="true">✓ </span>}
            {t('progress.summary', { ...info.progress })}
          </span>
          <button
            type="button"
            className="nodrag"
            aria-label={t('graph.open', { title: node.title })}
            onClick={() => actions.onZoom(node.id)}
          >
            {t('graph.zoom_in')}
          </button>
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

const NODE_TYPES = { plan: PlanNodeBox };

function buildLevel(view: ProjectView, parent: string | null, actions: GraphActions) {
  const level = view.project.nodes.filter((n) => n.parent_id === parent);
  const cells = layoutLevel(level);
  const nodes: FlowNode[] = level
    .filter((n) => view.nodes[n.id])
    .map((n) => {
      const cell = cells.get(n.id) ?? { column: 0, row: 0 };
      return {
        id: n.id,
        type: 'plan' as const,
        position: { x: cell.column * COLUMN_WIDTH, y: cell.row * ROW_HEIGHT },
        data: { node: n, info: view.nodes[n.id] as NodeView, actions },
      };
    })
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
  return (
    <ReactFlow
      nodes={nodes}
      edges={edges}
      nodeTypes={NODE_TYPES}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      onNodeClick={(_, node) =>
        node.data.info.kind === 'composite' ? actions.onZoom(node.id) : actions.onOpen(node.id)
      }
      nodesDraggable={false}
      fitView
      fitViewOptions={{ maxZoom: 1 }}
      proOptions={{ hideAttribution: true }}
    />
  );
}
