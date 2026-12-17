# 10 – Storage and configuration

Decisions: [ADR-0006](adr/0006-configuration-and-secrets.md), [ADR-0007](adr/0007-files-as-source-of-truth.md).

## Projects folder layout

```
<projects_dir>/
  index.json                 # cache for the home screen
  <project-uuid>.json        # one file per project: source of truth
  .trash/<project-uuid>.json # deleted projects
```

## Project file (`<uuid>.json`)

```json
{
  "schema_version": 1,
  "id": "6f1c…", "title": "Run a 10 km race", "goal": "…", "context": "…",
  "next_node_seq": 9, "revision": 3,
  "created_at": "2026-12-17T09:12:00Z", "updated_at": "2026-12-20T18:40:00Z",
  "nodes": [ { "id": "n1", "parent_id": null, "title": "…", "description": "…", "done_when": "…",
               "relevance": "…", "effort": "low", "timing": {"kind": "none"},
               "completed": true, "depends_on": [] } ],
  "chat": [ { "role": "user", "content": "…", "created_at": "…" } ]
}
```

Written with 2-space indentation and keys in the order above (readable diffs if the folder is under git).

## Index (`index.json`)

```json
{
  "schema_version": 1,
  "projects": [
    { "id": "6f1c…", "title": "…", "goal_excerpt": "first 160 chars", "updated_at": "…",
      "revision": 3, "progress": {"done": 2, "total": 12, "percent": 21}, "ready_count": 3 }
  ]
}
```

`ready_count` counts activities (leaves) with status `READY`.

Rebuilt from the project files when it is missing, unparsable, or when the set of `(id, revision)` differs from the files present.
Updated after every save and trash.

## Writes

Atomic: write `<name>.tmp` in the same folder → flush + `fsync` → `os.replace`. Save order: project file first, then index
(a crash in between only leaves a stale index, which self-heals).

## Settings

Location: `$XDG_CONFIG_HOME/planner/settings.json`, default `~/.config/planner/settings.json` (all platforms; `--config` overrides).
Created with mode `600`.

```json
{
  "schema_version": 1,
  "projects_dir": "/Users/me/Documents/Planner",
  "language": "it",
  "llm": {
    "provider": "anthropic",
    "model": "claude-sonnet-5-5",
    "base_url": null,
    "api_keys": { "anthropic": "sk-ant-…", "openai": null, "google": null, "xai": null, "local": null }
  }
}
```

## Precedence

**CLI flag > environment variable > settings file > default.** CLI and env values apply to the running process only
and are never written to the settings file. The settings API reports each value's source; the UI shows non-file values read-only.

| Setting | CLI flag | Environment variable | Default |
|---|---|---|---|
| projects folder | `--projects-dir PATH` | `PLANNER_PROJECTS_DIR` | none → onboarding |
| provider | `--provider NAME` | `PLANNER_PROVIDER` | none → prompt in settings |
| model | `--model NAME` | `PLANNER_MODEL` | provider suggestion |
| base URL | `--base-url URL` | `PLANNER_BASE_URL` | none |
| API key (active provider) | `--api-key KEY` | `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GOOGLE_API_KEY`, `XAI_API_KEY`, `PLANNER_LOCAL_API_KEY` | none |
| language | `--language en\|it` | `PLANNER_LANGUAGE` | browser language, else `en` |
| host / port | `--host`, `--port` | – | `127.0.0.1`, `8765` |
| open browser | `--no-browser` | – | open |
| settings file | `--config PATH` | `PLANNER_CONFIG` | see above |
| log level | `--log-level` | `PLANNER_LOG_LEVEL` | `INFO` |

Note: `--api-key` on the command line is visible in the shell history and process list; the README recommends env vars for daily use.

## Choosing a folder from the browser

Browsers cannot reveal absolute paths, so the folder is typed in a text field (with `~` expansion and server-side validation).
A native folder picker is in the backlog.
