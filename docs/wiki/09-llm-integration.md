# 09 – LLM integration

Decision: [ADR-0004](adr/0004-llm-change-sets.md). Implemented by the `LangChainPlanner` adapter behind the `LLMPlanner` port.

## Role and limits

The assistant is a planning assistant for **one project**. It can only:

- ask clarifying questions (reply with an empty change set), and
- propose a change set using the operations in [03](03-domain-model.md), **except `set_completed`**.

It has no access to files, settings, other projects or the internet. Its output is always validated by the domain
before it touches the draft.

## Providers

One active provider at a time, chosen in settings ([10](10-storage-and-configuration.md)).

| Provider | LangChain | Notes |
|---|---|---|
| `anthropic` | `init_chat_model(model, model_provider="anthropic")` (`langchain-anthropic`) | default model suggestion `claude-sonnet-5-5` |
| `openai` | `model_provider="openai"` (`langchain-openai`) | |
| `google` | `model_provider="google_genai"` (`langchain-google-genai`) | |
| `xai` | `model_provider="xai"` (`langchain-xai`) | Grok models |
| `local` | `ChatOpenAI(base_url=…, api_key=key or "not-needed")` | LM Studio (`http://localhost:1234/v1`), vLLM (`http://localhost:8000/v1`), any OpenAI-compatible server. The model must support tool calling. |
| scripted | `ScriptedChatModel` replays a JSON script | tests and end-to-end runs only: env `PLANNER_FAKE_LLM=<script.json>` replaces whatever provider is configured. The script is a list of `{"message", "operations"}` (a `respond` call) or `{"text"}` (plain text). |

Model names are free text in settings (providers change model lineups often). A missing provider, model or cloud
API key raises `LlmNotConfigured` (API `llm_not_configured`).

## What the model receives

1. **System prompt** (`adapters/llm_langchain/prompts/system.md`, versioned in the repo), containing:
   - role and limits above;
   - SMART rules: every activity is specific, has an observable `done_when` (number, artefact or event),
     an honest `effort`, a one-line `relevance`; recurring activities get a `cadence` timing and a `done_when` that states a finite target;
   - **never invent dates**: use `deadline` only when the user stated a time frame (today's date is provided to convert "in 3 months");
   - clarification rule: if information that would change the plan is missing (starting point, available time, constraints,
     what success looks like), ask focused questions and return no operations; iterate until clear;
     if the user asks to generate anyway, generate and record the assumptions in `context`;
   - keep `context` up to date with durable facts learned from the user (via `update_project`);
   - structure rules: max two levels, dependencies only between siblings, acyclic, prefer few top-level phases
     (typically 3–7) with 2–8 activities each; mostly sequential with parallel secondary activities where natural;
   - id rule: new nodes use ids `n<k>` with `k ≥ next_node_seq`, consecutive;
   - order rule: operations run in order; add a node before any operation that references it;
   - never change completion; preserve nodes the user did not ask to change;
   - reply in the language of the user's last message; node content in the same language unless asked otherwise;
   - always answer by calling the `respond` tool.
2. **Project payload** as JSON: `title, goal, context, next_node_seq, today`, and `nodes` (all fields incl. `completed`).
   Chat is not included in this payload.
3. **History**: the last 20 chat messages (user and assistant text only); leading assistant messages of that window
   are dropped, so it always starts with a user message.
4. **The new user message.**

## The `respond` tool (final answer)

```json
{
  "message": "string – text shown in the chat",
  "operations": [ /* Operation objects, see 03; empty for clarifications */ ]
}
```

The JSON Schema of `respond` is generated from the Pydantic operation models (minus `set_completed`), so the prompt,
the schema and the domain cannot drift apart. In `add_node`, `done_when` is required and non-empty (the domain also
rejects a blank one when the origin is `llm`, because models may ignore schema constraints).

The schema is made portable before it is sent: `$ref`s are inlined, `oneOf` becomes `anyOf`, `const` becomes a
one-value `enum`, and `discriminator` and model `title`s are removed. Cloud providers are called with
`tool_choice="any"` (the model must call a tool); `local` is not forced, because server support varies.
For `google` the schema is further simplified, because `langchain-google-genai` drops `anyOf` inside array items and
keeps only one branch of other unions: every union of objects becomes one object with all fields, the discriminator
enums joined (`op`, `kind`) and each variant's required fields listed in its description. The domain and the retry loop
still check every operation.

A tool call whose arguments are not valid JSON (`invalid_tool_calls`) gets a tool result asking for valid JSON and
counts as a retry. If the user saves while the model is thinking, the reply is applied to the just-saved version.

## Loop, validation and retries

```
bind_tools([*registry.tools(), respond]) ──► model
   ├─ calls a registry tool  → run it, append result, call model again (max 5 tool rounds)
   ├─ calls respond          → parse → apply change set (origin=llm) on a draft copy
   │      ├─ ok              → store draft, return message + summary
   │      └─ DomainError     → append error (code, message, op index) as tool result, retry (max 2)
   └─ plain text, no tool    → one retry reminding to call respond; then accept the text as a message with no operations
```

After the final failed retry the user sees "The assistant's changes could not be applied: <reason>" (`PlannerInvalid`,
API `llm_invalid` 422) and the plan is unchanged. A provider failure or the 120 s timeout raises `PlannerError`
(API `llm_error` 502); its message passes through `scrub`, which replaces every configured API key with its masked
form. INFO logs record the model class, attempt and duration; content only at DEBUG (N13). An empty plain-text
answer after the reminder is a `PlannerError` (`llm_error`), never an empty chat message.

`ChatService` stores the user message in the draft before calling the model, so it stays in the chat whatever
happens next (except `llm_not_configured`: the request never reaches a model and nothing is stored). Other requests
can run while the model thinks (ADR-0010), so `validate` checks the change set against the draft as it is at that
moment and the reply is applied to the current draft: a tick made meanwhile is kept.

## Future tools

A tool implements:

```python
class PlannerTool(Protocol):
    name: str
    description: str
    args_schema: type[BaseModel]
    async def run(self, args: BaseModel, project: Project) -> str: ...   # read-only w.r.t. the project
```

Tools may read the project and external sources but **never modify the draft directly**: every change still goes
through `respond` and the domain validation. v1 registers no tools.

## Response delivery

v1 returns the reply when complete; the UI shows a cancellable "thinking" state. Streaming the `message` field is in the backlog
([plan.md](plan.md)).
