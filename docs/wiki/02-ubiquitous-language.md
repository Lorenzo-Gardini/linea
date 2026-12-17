# 02 – Ubiquitous language

Use these terms **verbatim** in code (class, function and field names), UI copy (through translations), prompts and tests.
Code identifiers are given in `code font`.

| Term | Code | Meaning |
|---|---|---|
| **Project** | `Project` | One user goal and its plan. The aggregate root. |
| **Goal** | `Project.goal` | The objective of the project in a few sentences, ideally SMART at project level. |
| **Context** | `Project.context` | A concise, editable summary of what is known about the user and their constraints (starting point, availability, limits). Always sent to the LLM. |
| **Node** | `Node` | Any element of the plan graph. Is either an *activity* or a *composite*. |
| **Activity** | `NodeKind.ACTIVITY` | A node with no children. The only kind of node that the user ticks as completed. Also called *leaf*. |
| **Composite** | `NodeKind.COMPOSITE` | A top-level node that has at least one child. Its completion and progress are derived from its children. The kind is **derived**, never stored. |
| **Level** | – | A set of sibling nodes shown together: the *top level* (nodes with no parent) or the *inner level* of one composite. Max two levels exist. |
| **Siblings** | – | Nodes with the same `parent_id` (including both `None`). |
| **Dependency** | `Node.depends_on` | "B depends on A": A should be done before B. Only between siblings. Drawn as an arrow A → B. |
| **Predecessor** | – | A node that another node depends on. |
| **Main chain** | – | The longest dependency path in a level; drawn on the central row by the layout. |
| **SMART fields** | – | `title` + `description` (Specific), `done_when` (Measurable), `effort` (Achievable), `relevance` (Relevant), `timing` (Time-bound). |
| **Done-when** | `Node.done_when` | The observable criterion that makes an activity verifiable: a number, an artefact or an event. For recurring activities it states the target ("ran ≥3×/week for 4 consecutive weeks"). |
| **Relevance** | `Node.relevance` | One line on how the node serves the goal of its parent level. |
| **Effort** | `Effort` (`low`, `medium`, `high`) | Estimated effort. Shown as a traffic light **with its label**. Weights 1/2/3 in the percentage. |
| **Timing** | `Timing` | Time-bound aspect: `none` (default), `deadline` (a date the user stated) or `cadence` (free text such as "3× per week"). |
| **Completed** | `Node.completed` | User-set flag on an activity: "I did it and the done-when is met". Only the user sets it. |
| **Complete** | `is_complete()` | Derived: an activity is complete if `completed`; a composite is complete if all its children are complete. |
| **Ready** | `Status.READY` | Derived status of an incomplete node whose predecessors (and whose parent's predecessors) are all complete. "What to do now." |
| **Waiting** | `Status.WAITING` | Derived status of an incomplete node with at least one incomplete predecessor (or whose parent is waiting). Soft: it never blocks ticking. |
| **Progress** | `Progress` | For a node set: `done/total` counted over activities (leaves), plus `percent` weighted by effort. |
| **Saved version** | – | The project as last written to disk. |
| **Draft** | `Draft` | The working copy of a project, held by the server, that receives *every* change (LLM, manual edits, ticks). Becomes the saved version on **Save**. |
| **Save** | `save` | Write the draft to disk, replacing the saved version. |
| **Discard** | `discard` | Throw away the draft's plan changes and return to the saved version (chat messages are kept). |
| **Revision** | `Project.revision` | Integer incremented on each save; used to detect that a file changed elsewhere (conflict). |
| **Operation** | `Operation` | One atomic edit to a project (`add_node`, `update_node`, `move_node`, `delete_node`, `add_dependency`, `remove_dependency`, `update_project`, `set_completed`). |
| **Change set** | `ChangeSet` | An ordered list of operations applied all-or-nothing. The LLM's answer contains one. |
| **Origin** | `Origin` (`user`, `llm`) | Who submitted a change set. `set_completed` is accepted only from `user`. |
| **Change marker** | `ChangeMarker` (`added`, `modified`, `deleted`) | Derived difference of a node between draft and saved version, shown on the graph until save. |
| **Conversation** | `Project.chat` | The chat messages of a project, saved with it. |
| **Chat message** | `ChatMessage` | `role` (`user` / `assistant`), `content`, `created_at`. |
| **Clarification** | – | An assistant reply that asks questions and carries an empty change set. |
| **Projects folder** | `Settings.projects_dir` | The folder holding all project files and the index. |
| **Index** | `index.json` | A cache of project metadata for the home screen. Always rebuildable from the project files. |
| **Trash** | `.trash/` | Sub-folder of the projects folder where deleted projects are moved. |
| **Settings** | `Settings` | App configuration (projects folder, language, LLM provider, model, base URL, API keys). |
| **Provider** | `Provider` (`anthropic`, `google`, `xai`, `openai`, `local`) | The LLM vendor. `local` = any OpenAI-compatible server. |
| **Tool** | `PlannerTool` | A future capability the LLM may call before answering (none in v1). Registered in the `ToolRegistry`. |
