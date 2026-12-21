# Scenario Agent Builder

A skill for Cursor and Claude that builds, converts, reviews and fixes scenario-based voice agents (`scenario_config` v2).
It asks a few questions, writes the JSON, checks it with `check_v2.py` and can rate an existing config with `review_v2.py`.

## Install

- **Cursor (plugin / team marketplace):** add this repo as a team marketplace (Dashboard > Settings > Plugins > Import), then install
  *Scenario Agent Builder* from the marketplace.
- **Any agent, from the command line:** `npx skills add <owner>/scenario-agent-builder -a claude-code -a cursor -y`

Needs Python 3 for the offline checker. Layout: `.cursor-plugin/` (plugin and marketplace manifests), `skills/scenario-agent-builder/` (the skill).
