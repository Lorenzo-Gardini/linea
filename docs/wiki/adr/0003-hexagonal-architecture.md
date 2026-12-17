# ADR-0003 – Hexagonal architecture with a Pydantic domain

- **Status:** Accepted · 2026-12-17

## Context
The project follows DDD and must later support other storage back-ends (SQL/NoSQL) and LLM tools without touching domain rules.

## Decision
Layers `domain → application (ports) → adapters` as in [05](../05-architecture.md). Ports are `typing.Protocol`s.
Domain models use **Pydantic v2** models: it is a validation library, not infrastructure, and it lets the same models
produce the API schema, the file format and the LLM tool schema without mapping layers.

## Alternatives
- Pure dataclasses in the domain + mappers in adapters: stricter purity, but three copies of the same model to keep in sync.

## Consequences
The domain depends on Pydantic only. Storage-specific concerns (e.g. ORM models) stay in their adapters if a DB is added.
