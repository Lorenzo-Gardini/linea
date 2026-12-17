# ADR-0006 – Configuration precedence and API key storage

- **Status:** Accepted · 2026-12-17

## Decision
Settings live in `~/.config/planner/settings.json` (XDG respected), mode `600`, outside the projects folder.
Precedence: CLI flag > environment variable > settings file > default; CLI/env values are never persisted.
The API returns keys masked only.

## Alternatives
- OS keychain via `keyring`: safer at rest, extra dependency, unreliable on headless Linux. Easy to add later behind `SettingsStore`.

## Consequences
Keys are plaintext at rest, protected by file permissions (same model as many CLI tools). The projects folder can be synced or versioned safely.
