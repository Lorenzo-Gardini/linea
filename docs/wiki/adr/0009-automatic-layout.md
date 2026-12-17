# ADR-0009 – Automatic graph layout

- **Status:** Accepted · 2026-12-17

## Decision
Node positions are always computed, never stored: left-to-right layers by longest path; the main chain on the central row;
secondary nodes above/below. Implemented as a pure, unit-tested TypeScript function.

## Alternatives
- Free positions saved in the file: LLM-created nodes would need placement anyway and positions become maintenance.

## Consequences
No position data in the file format; users cannot arrange nodes by hand.
