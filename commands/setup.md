---
description: Set up the Salesforce QA Kit in this project, or update a project already set up: installs what's missing, keeps a reference copy of the kit, signs in to the sandbox and copies the harness and templates in with your answers
---

Read `${CLAUDE_PLUGIN_ROOT}/SETUP.md` in full and follow it to set up the Salesforce QA Kit in this project, with these differences, since it was started from the plugin rather than from the setup line:

- `<branch>` is `main`.
- Wherever the guide says to paste the setup line again, say to run `/salesforce-qa-kit:setup` again instead.
- Copy templates from the kit folder (`~/salesforce-qa-kit`) as the guide says, not from the plugin's own folder. The kit folder has the kit's history, which `.kit-version` and updates rely on; the plugin's copy has none. Never edit the plugin's folder.

$ARGUMENTS
