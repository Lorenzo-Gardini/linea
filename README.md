<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/linea-mark-dark.svg">
  <img src="docs/assets/linea-mark-light.svg" alt="Linea" width="112" height="56">
</picture>

<h1>Linea</h1>

<p><strong>Turn a personal goal into a line of small, verifiable steps.</strong><br>
Plan it with an AI assistant or by hand, tick steps as you go, and keep everything on your own computer.</p>

<p>
  <a href="#quick-start">Quick start</a> ·
  <a href="#connect-an-assistant">Connect an assistant</a> ·
  <a href="#use-a-local-model">Local models</a> ·
  <a href="#where-your-data-lives">Your data</a> ·
  <a href="#development">Development</a>
</p>

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshots/project-dark.png">
  <img src="docs/assets/screenshots/project-light.png" alt="A project in Linea: the plan for running a 10 km race drawn as a line of stations, with the next step marked in yellow and the conversation with the assistant on the right." width="100%">
</picture>

## What it does

Goals like "get fit" or "change job" stall because they stay vague. Linea turns one goal into a small plan you can
check off:

- **Plan through a chat.** Describe the goal in your own words. The assistant asks what it needs to know (where you
  start, how much time you have), then proposes a plan. Ask it to change anything, or edit the plan yourself.
- **Every step is verifiable.** Each activity has a *done when*: an observable result such as "5 km without
  stopping". Effort (low, medium, high) and timing (a deadline you stated, or a cadence such as "3 times a week")
  sit beside it. The assistant is instructed never to invent dates you did not give.
- **The plan is a line.** Activities are stations; steps that must come first are connected; a phase can hold its own
  small line of activities (two levels at most). The next step you can take is marked in yellow.
- **Progress you can trust.** Each level shows how many activities are done and a percentage weighted by effort.
  Only you mark an activity as completed; the assistant cannot.
- **Nothing changes until you save.** Every edit, from you or the assistant, goes into a draft and is highlighted.
  Save writes the project file; Discard goes back to the saved version.
- **English and Italian**, light and dark theme, keyboard support.

<table>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshots/home-dark.png"><img src="docs/assets/screenshots/home-light.png" alt="The home screen: one card per project, each with its progress drawn as a line and its number of ready activities."></picture></td>
    <td width="50%"><img src="docs/assets/screenshots/inner-light.png" alt="Inside a phase: its activities drawn on a blue line, the breadcrumb leading back to the whole plan."></td>
  </tr>
  <tr>
    <td>Every project at a glance, newest first.</td>
    <td>Open a phase to see its own activities.</td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/assets/screenshots/card-light.png" alt="An activity opened beside the plan: title, description, done when, relevance, effort, timing and completion."></td>
  </tr>
  <tr>
    <td colspan="2">Open an activity to edit it: what it is, when it counts as done, its effort and timing.</td>
  </tr>
</table>

## Quick start

You need **Python 3.14** and **[uv](https://docs.astral.sh/uv/)**. Node.js is not needed to run the app.

```bash
git clone <this repository>
cd planner
uv run planner
```

The first run installs the dependencies. Your browser then opens at <http://127.0.0.1:8765> and asks:

1. **Where to keep your projects.** The suggested folder is `~/Documents/Planner`; Linea can create it.
2. **Which assistant to use.** Pick a provider and paste an API key, or skip: you can plan entirely by hand and add
   an assistant later in **Settings**.

Then press **New project** and describe your goal in the chat.

## Connect an assistant

Linea works with one provider at a time. Set it in **Settings**, or start Linea with environment variables or
command-line flags.

| Provider | `--provider` | API key variable | Model name (examples, check your provider) |
| --- | --- | --- | --- |
| Anthropic | `anthropic` | `ANTHROPIC_API_KEY` | suggested by default: `claude-sonnet-5-5` |
| OpenAI | `openai` | `OPENAI_API_KEY` | any chat model with tool calling |
| Google | `google` | `GOOGLE_API_KEY` | any Gemini model with function calling |
| xAI | `xai` | `XAI_API_KEY` | any Grok model with tool calling |
| Local server | `local` | `PLANNER_LOCAL_API_KEY` (optional) | the model your server has loaded |

```bash
export ANTHROPIC_API_KEY=sk-ant-...
uv run planner --provider anthropic

# or any provider, naming the model
export OPENAI_API_KEY=sk-...
uv run planner --provider openai --model <model-name>
```

Values are resolved in this order: **command-line flag › environment variable › settings file › default**. Flags
apply to that run only and are never saved. **Test connection** in Settings sends a short request and reports the
provider's answer or error.

Your API key stays on your computer: Settings shows it masked (`sk-…a3f`), it never reaches the browser or the logs,
and the settings file is readable only by you. Prefer environment variables to `--api-key`, which ends up in your
shell history.

## Use a local model

Any server with an OpenAI-compatible API works, as long as the model supports **tool calling** (Linea receives the
plan changes through a tool). A model without it can still chat, but cannot change the plan.

**LM Studio**: load a model with tool support, start the local server (default `http://localhost:1234/v1`), then:

```bash
uv run planner --provider local --base-url http://localhost:1234/v1 --model <model-id>
```

**vLLM**: serve a model with automatic tool choice enabled, using the tool-call parser that matches the model
(see the vLLM documentation for the right `--tool-call-parser`):

```bash
vllm serve <model> --enable-auto-tool-choice --tool-call-parser <parser>
uv run planner --provider local --base-url http://localhost:8000/v1 --model <model>
```

## Where your data lives

| What | Where |
| --- | --- |
| Projects | one `<id>.json` file per project in the folder you chose |
| Home screen cache | `index.json` in the same folder (rebuilt automatically if it is missing or stale) |
| Deleted projects | moved to `.trash/` in the same folder, never erased |
| Settings | `~/.config/planner/settings.json` (or `$XDG_CONFIG_HOME/planner/`, or `--config PATH`) |

Files are written atomically, so a crash never leaves a half-written project. By default Linea listens only on `127.0.0.1`, and it
sends nothing anywhere except your messages and the plan to the provider you configured. To use the projects on
several computers, put the folder in a synced directory.

<details>
<summary><strong>All command-line options</strong></summary>

| Flag | Environment variable | Meaning |
| --- | --- | --- |
| `--provider NAME` | `PLANNER_PROVIDER` | `anthropic`, `openai`, `google`, `xai` or `local` |
| `--model NAME` | `PLANNER_MODEL` | model name, free text |
| `--api-key KEY` | see the table above | key for the active provider |
| `--base-url URL` | `PLANNER_BASE_URL` | address of a local server |
| `--projects-dir PATH` | `PLANNER_PROJECTS_DIR` | projects folder |
| `--language en\|it` | `PLANNER_LANGUAGE` | interface language (default: your browser's) |
| `--config PATH` | `PLANNER_CONFIG` | settings file |
| `--log-level LEVEL` | `PLANNER_LOG_LEVEL` | `critical` … `debug` (default `info`) |
| `--host HOST`, `--port PORT` | | default `127.0.0.1:8765`; another host prints a warning |
| `--no-browser` | | do not open the browser |

</details>

## Development

Linea is a FastAPI backend (Python 3.14, domain logic with no I/O) serving a React + TypeScript single-page app built
with Vite, with the graph drawn by React Flow. The assistant runs through LangChain.

```bash
uv run pytest                                   # backend tests
uv run ruff check && uv run ruff format --check && uv run mypy src
cd frontend && npm install
npm run dev                                     # dev server, proxies /api to a running `uv run planner`
npm test && npm run lint && npm run typecheck   # unit tests and checks
npm run e2e                                     # end-to-end tests against real servers with a scripted assistant
npm run build                                   # writes the app into src/planner/static (committed)
npx playwright test -c playwright.docs.config.ts  # regenerates the screenshots in this README
```

Start with [AGENTS.md](AGENTS.md): it explains how the project is organised and points to the
[wiki](docs/wiki/index.md), which holds the requirements, domain rules, decisions (ADRs) and plan. The visual system
is described in [DESIGN.md](DESIGN.md) and the product context in [PRODUCT.md](PRODUCT.md).

The package and command are still called `planner`; Linea is the name of the app.

<sub>Version 0.1.0. Released under the [MIT licence](LICENSE). Screenshots show demo content produced with a scripted assistant.</sub>
