# ADR-0008 – Two levels, sibling-only dependencies, soft blocking

- **Status:** Accepted · 2026-12-17

## Decision
- At most two levels: top-level nodes may be composites; their children are activities.
- Dependencies only between siblings. A dependency on a composite applies to all its children (used by the *ready* status).
- Dependencies never block ticking; they only drive the *ready* / *waiting* statuses.
- Progress: fraction over leaf activities; percentage weighted by effort (1/2/3).
- Recurring activities: one checkbox; `done_when` states a finite target.

## Alternatives
- Cross-level dependencies: more precise, but arrows to invisible nodes in zoomed views and harder validation.
- Hard blocking: forces users to falsify the graph when reality happens out of order.

## Consequences
Every zoomed view is a self-contained DAG; validation is local to a level.
