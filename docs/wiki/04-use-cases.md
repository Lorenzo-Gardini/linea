# 04 – Use cases

Each use case lists acceptance criteria (AC). A use case is done when all its ACs are covered by tests
([08](08-testing-strategy.md)) and pass. Screens are described in [11](11-user-interface.md).

## UC1 – First launch: choose the projects folder

The user runs `uv run planner` for the first time; the browser opens on an onboarding screen.

- AC1 The onboarding screen appears when no projects folder is configured (not in settings, env or CLI).
- AC2 A text field suggests `~/Documents/Planner`; `~` is expanded on the server.
- AC3 If the folder does not exist, the user is offered to create it; non-writable paths show an error.
- AC4 On confirm, the folder is stored in the settings file and the home screen opens.
- AC5 If the folder already contains projects, they appear on the home screen.

## UC2 – Browse projects (home)

- AC1 Projects appear as cards sorted by last modification, newest first.
- AC2 Each card shows title, the beginning of the goal, a progress bar with percent and fraction, the number of ready activities and a relative "last modified".
- AC3 A "New project" card is always first.
- AC4 If `index.json` is missing, corrupt or out of sync with the project files, it is rebuilt silently.

## UC3 – Create a project through the chat

- AC1 "New project" opens an empty project view in draft state with the chat focused.
- AC2 If the goal lacks information that would change the plan (starting point, available time, constraints, what success means), the assistant asks questions and returns no operations; it may iterate as many times as needed.
- AC3 If the user says to generate anyway, the assistant generates with its assumptions written in `context`.
- AC4 When the goal is clear, the assistant proposes title, goal, context and a two-level DAG; every activity has a non-empty done-when.
- AC5 No deadline appears unless the user stated a time frame.
- AC6 Nothing is written to disk until Save.
- AC7 A project can also be built entirely by hand without the chat.

## UC4 – Refine the plan through the chat

- AC1 The LLM receives the full draft project (title, goal, context, nodes with completion, `next_node_seq`) and the last 20 chat messages.
- AC2 Valid changes are applied to the draft; added, modified and deleted nodes show markers until save.
- AC3 After the reply, a one-line summary appears in the chat ("+3 added · 2 modified · 1 deleted").
- AC4 An invalid change set is sent back to the LLM with the error, at most 2 retries; after that the user sees an error and the draft is unchanged.
- AC5 Completion of activities is never changed by the LLM; moved activities keep their completion.

## UC5 – Navigate the plan

- AC1 The project view shows the top level as a graph laid out left to right, main chain on the central row.
- AC2 Each node shows its title; activities show effort and status (completed, ready, waiting); composites show their progress (fraction and percent).
- AC3 Clicking a composite zooms into its inner level with an animated transition; a breadcrumb leads back.
- AC4 The header shows the project progress (fraction and percent).
- AC5 Clicking an activity opens its card.

## UC6 – Edit a node card

- AC1 The card shows and lets the user edit title, description, done-when, relevance, effort (traffic light with label), timing.
- AC2 Activities show a completion checkbox; composites show their derived progress instead.
- AC3 An activity with an empty done-when shows a "not verifiable yet" hint.
- AC4 Edits are applied to the draft as `update_node` operations.

## UC7 – Complete an activity

- AC1 Ticking the checkbox applies `set_completed` to the draft.
- AC2 Ticking a waiting activity is allowed and shows a non-blocking notice.
- AC3 When all children of a composite are complete, the composite turns green; progress values update everywhere.

## UC8 – Edit the graph by hand

- AC1 "+" adds a node in the current level (opens its card).
- AC2 Dragging from one node's handle to another creates a dependency; cycles and cross-level arrows are refused with a message.
- AC3 Selecting a node or arrow and pressing Delete/Backspace removes it (deleting a composite asks for confirmation; deleting a completed activity warns).
- AC4 Adding a child to an activity turns it into a composite (from the card: "Split into sub-activities").
- AC5 Moving a node to another level is possible from its card ("Move to…").

## UC9 – Save

- AC1 An unsaved-changes indicator is visible whenever the draft differs from the saved version.
- AC2 Save (button or Cmd/Ctrl+S) writes the project file atomically, updates the index, increments revision and clears markers.
- AC3 If the file changed on disk since the draft was opened, the user chooses between overwrite and reload.

## UC10 – Discard and leave

- AC1 Discard reverts the plan (nodes, title, goal, context) to the saved version after confirmation; chat messages are kept.
  For a never-saved project, Discard abandons it and returns home.
- AC2 Leaving the project or closing the tab with unsaved changes asks for confirmation.

## UC11 – Delete a project

- AC1 From the card menu, after confirmation, the project file is moved to `.trash/` and removed from the index.

## UC12 – Configure the LLM

- AC1 Settings let the user choose the active provider, model name, base URL (local) and API key per provider.
- AC2 Keys are shown masked (`sk-…a3f`); the full key never reaches the browser.
- AC3 Values coming from CLI flags or environment variables are shown read-only with their source.
- AC4 A "Test connection" button sends a minimal request and reports success or the provider's error.

## UC13 – Change the projects folder

- AC1 Settings let the user point to another folder (same validation as UC1). No file is moved.

## UC14 – Launch with overrides

- AC1 `uv run planner --help` lists flags; CLI values override env vars, which override the settings file; CLI values are not persisted.

## UC15 – Change language

- AC1 Settings offer English and Italian; default follows the browser language, falling back to English.
- AC2 The choice is persisted and applies immediately.
- AC3 The assistant replies in the language the user writes in.
