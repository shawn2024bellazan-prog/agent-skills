# Marketplace kit

Builds `marketplace-template`, the base for new marketplaces.

**Not run end to end yet.** The full build was blocked in the chat where it was written, so the first run is also the first test.

## Run it

From this repository in a codespace, so that the template is created beside the repository and not inside it:

```bash
cd /workspaces
bash agent-skills/marketplace-kit/run.sh
```

It needs git, Python 3 and internet access. A good run prints `PASS` three times and ends with `DONE`.

## What it does

1. Copies the `feat/scaffold-scripts` branch of `agent-skills` to a temporary folder.
2. Creates `marketplace-template/` from it. It stops if that folder exists.
3. Builds and checks the template.
4. Generates a sample marketplace in a temporary folder and adds a plugin to it, as a test.

It does not push, commit or install anything.

## Files

| File | Purpose |
|------|---------|
| `run.sh` | Runs the steps above. |
| `assemble.py` | Creates the template folder, including `AGENTS.md` and the skill instructions. |
| `scaffold.py` | Turns a model and a template into files. Copied into every skill. |
| `check_skill.py` | Checks a skill against the rules. |
| `marketplace.py` | Lists, builds, checks, extends and generates marketplaces. |
