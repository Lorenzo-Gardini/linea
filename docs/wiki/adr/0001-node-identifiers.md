# ADR-0001 – Node identifiers

- **Status:** Accepted · 2026-12-17

## Context
Nodes need stable identities so that unchanged nodes keep their state across LLM edits, and the LLM must reference them reliably.

## Decision
Node ids are short per-project sequential strings `n1, n2, …`. The project stores `next_node_seq`; ids are never reused.
The LLM assigns ids to new nodes starting from `next_node_seq` (given in its payload); the domain validates them.
Projects use a UUID (it is the file name and must not collide across folders).

## Alternatives
- UUIDs for nodes: globally unique, but long, token-heavy and easy for an LLM to mistype.
- Temporary references resolved by the server: more machinery for no gain at this scale.

## Consequences
Readable ids in JSON and prompts; cheap context. Ids are only unique within a project (fine: nodes never move across projects).
