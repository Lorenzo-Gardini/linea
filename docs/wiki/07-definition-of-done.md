# 07 – Definition of Done

A task in [plan.md](plan.md) is done only when **all** of these hold:

1. **Behaviour** – The acceptance criteria of the related use case(s) in [04](04-use-cases.md) are met.
2. **Tests** – New domain logic was written test-first; tests at the right level exist ([08](08-testing-strategy.md)); `uv run pytest` and `npm test` pass.
3. **Quality gates** – `uv run ruff check`, `uv run ruff format --check`, `uv run mypy src` and `npm run lint && npm run typecheck` pass with no new warnings.
4. **Domain language** – Names in code, UI and prompts match [02 – Ubiquitous language](02-ubiquitous-language.md); new terms were added there first.
5. **i18n** – Every new UI string exists in `en.json` and `it.json`.
6. **Wiki** – Affected pages are updated; a decision that changes architecture, data format or domain rules has an ADR.
7. **Data safety** – Changes touching storage keep writes atomic and stay compatible with existing files (or add a migration and bump `schema_version`).
8. **Plan** – The task is ticked in [plan.md](plan.md), with a short note if scope changed.
9. **Open points** – Every known issue left unfixed (deferred review finding, accepted limitation) is listed in
   [plan.md](plan.md) § Open points.

For frontend tasks, additionally: checked in the running app at desktop width in light and dark mode (if supported),
keyboard-only path works, no console errors.
