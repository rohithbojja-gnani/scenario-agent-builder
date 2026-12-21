# Scenario Agent Builder

A skill for Cursor and Claude that builds, converts, reviews and fixes scenario-based voice agents (`scenario_config` v2).
It asks a few questions, writes the JSON, checks it with `check_v2.py` and can rate an existing config with `review_v2.py`.

## Install

- **Cursor:** open the plugin marketplace, find *Scenario Agent Builder* in the Gnani team marketplace and install it.
- **Claude Code:** `/plugin marketplace add rohithbojja-gnani/scenario-agent-builder`, then
  `/plugin install scenario-agent-builder@gnani-plugins`. (Replace the repository path if the repo moves.)
- **Any agent, from the command line:** `npx skills add rohithbojja-gnani/scenario-agent-builder -a claude-code -a cursor -y`

Needs Python 3 for the offline checker. Layout: `.cursor-plugin/` and `.claude-plugin/` (plugin and marketplace manifests), `skills/scenario-agent-builder/` (the skill).
