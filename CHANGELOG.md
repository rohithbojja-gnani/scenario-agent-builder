# Changelog

Bump the version in `.cursor-plugin/plugin.json` and `.claude-plugin/plugin.json` (same number) and add an entry here for
every change under `skills/`. Claude Code decides whether to update from the version number.

## 1.0.0
- Walkthrough: asks languages, tools, per-call/extracted/system variables, fixed lines and client rules; every question optional.
- Output limited to the five scenario_config keys; the agent writes files, runs the checker and fixes issues.
- Filler on every transition, hand-off-only scenarios merged, fixed lines as say-only scenarios.
- Checker aligned with the platform's save-time validator and the editor (limits, system variables, ASCII enum options).
- Lints: control syntax in text, gated-only exits, unlinked exits, unconfirmed per-call variables.
- Review mode: `review_v2.py` rates an existing v2 config (0-100) and lists fixes.
- Packaged as a Cursor plugin and a Claude Code plugin.
