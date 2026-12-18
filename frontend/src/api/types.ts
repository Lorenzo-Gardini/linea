// TypeScript mirror of the REST API (docs/wiki/05-architecture.md). No domain rules here.

export type Effort = 'low' | 'medium' | 'high';
export type Timing =
  | { kind: 'none' }
  | { kind: 'deadline'; date: string }
  | { kind: 'cadence'; text: string };

export interface Progress {
  done: number;
  total: number;
  percent: number;
}

export interface NewNode {
  id: string;
  parent_id: string | null;
  title: string;
  description?: string;
  done_when?: string;
  relevance?: string;
  effort?: Effort;
  timing?: Timing;
  depends_on?: string[];
}

export interface PlanNode extends Required<NewNode> {
  completed: boolean;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
}

export interface Project {
  id: string;
  title: string;
  goal: string;
  context: string;
  nodes: PlanNode[];
  next_node_seq: number;
  revision: number;
  created_at: string;
  updated_at: string;
  chat: ChatMessage[];
}

export type NodeKind = 'activity' | 'composite';
export type Status = 'ready' | 'waiting' | 'completed';
export type Marker = 'added' | 'modified' | 'deleted';

export interface NodeView {
  kind: NodeKind;
  status: Status;
  progress: Progress;
  marker: Marker | null;
}

export interface ProjectView {
  project: Project;
  progress: Progress;
  ready_count: number;
  nodes: Record<string, NodeView>;
  ghosts: PlanNode[];
  dirty: boolean;
  base_revision: number;
}

export interface ProjectSummary {
  id: string;
  title: string;
  goal_excerpt: string;
  updated_at: string | null;
  revision: number;
  progress: Progress;
  ready_count: number;
  next_ready_title: string | null;
  readable: boolean;
  error: string | null;
}

export type Source = 'cli' | 'env' | 'file' | 'default';
export type Provider = 'anthropic' | 'openai' | 'google' | 'xai' | 'local';
export const PROVIDERS: Provider[] = ['anthropic', 'openai', 'google', 'xai', 'local'];

export interface SourcedView {
  value: string | null;
  source: Source;
}

export interface SettingsView {
  settings_path: string;
  projects_dir: SourcedView;
  language: SourcedView;
  provider: SourcedView;
  model: SourcedView;
  base_url: SourcedView;
  api_keys: Record<Provider, SourcedView>;
  needs_onboarding: boolean;
}

export interface SettingsPatch {
  projects_dir?: string;
  language?: 'en' | 'it' | null;
  provider?: Provider | null;
  model?: string | null;
  base_url?: string | null;
  api_keys?: Partial<Record<Provider, string | null>>;
}

export interface FolderCheck {
  path: string;
  exists: boolean;
  writable: boolean;
  created: boolean;
}

export interface ChangeSummary {
  added: number;
  modified: number;
  deleted: number;
}

export interface ChatResult {
  view: ProjectView;
  reply: string;
  summary: ChangeSummary;
}

export type NodeChanges = Partial<
  Pick<PlanNode, 'title' | 'description' | 'done_when' | 'relevance' | 'effort' | 'timing'>
>;

export type Operation =
  | { op: 'add_node'; node: NewNode }
  | { op: 'update_node'; id: string; changes: NodeChanges }
  | { op: 'move_node'; id: string; parent_id: string | null }
  | { op: 'delete_node'; id: string }
  | { op: 'add_dependency'; id: string; depends_on: string }
  | { op: 'remove_dependency'; id: string; depends_on: string }
  | { op: 'update_project'; changes: Partial<Pick<Project, 'title' | 'goal' | 'context'>> }
  | { op: 'set_completed'; id: string; completed: boolean };
