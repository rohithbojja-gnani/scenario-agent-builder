# Scenario Agent Builder

A skill for Cursor and Claude that builds, converts, reviews and fixes scenario-based voice agents (`scenario_config` v2).
It asks a few questions, writes the JSON, checks it with `check_v2.py` and can rate an existing config with `review_v2.py`.

## Install

- **Cursor:** open the plugin marketplace, find *Scenario Agent Builder* in the Gnani team marketplace and install it.
- **Claude Code:** `/plugin marketplace add rohithbojja-gnani/scenario-agent-builder`, then
  `/plugin install scenario-agent-builder@gnani-plugins`. (Replace the repository path if the repo moves.)
- **Any agent, from the command line:** `npx skills add rohithbojja-gnani/scenario-agent-builder -a claude-code -a cursor -y`

Needs Python 3 for the offline checker. Layout: `.cursor-plugin/` and `.claude-plugin/` (plugin and marketplace manifests), `skills/scenario-agent-builder/` (the skill).

## Keeping it up to date

Every change under `skills/` needs a version bump (same number in `.cursor-plugin/plugin.json` and `.claude-plugin/plugin.json`)
and a `CHANGELOG.md` entry; CI (`tools/check_release.py`) fails otherwise. Claude Code decides whether to update from that number.

- **Claude Code:** `claude plugin marketplace update`, then `claude plugin update scenario-agent-builder@gnani-plugins`, then restart.
- **Cursor team marketplace:** updates after the marketplace is refreshed (automatic when it is a GitHub import) or the skill is re-published.
- **npx:** `npx skills update`.
