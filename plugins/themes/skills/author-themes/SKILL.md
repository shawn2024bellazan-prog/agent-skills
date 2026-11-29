---
name: author-themes
description: "Author or edit AGENTS custom color themes as JSON. Use when defining a theme's built-in base preset and color-token overrides; use output styles for response formatting rather than terminal colors."
---

# Themes

## Purpose

Create a global AGENTS color theme using a supported base preset and explicit token overrides.

## When to Use

- Creating or editing a theme JSON file.
- Choosing a built-in base preset and specifying color-token overrides.
- Selecting an existing custom theme.

## When Not to Use

- Changing response tone or formatting; use `author-output-styles`.
- Changing project-shared instructions or runtime settings.

## Inputs

| Input | Required | Description |
|-------|----------|-------------|
| Theme appearance | Yes | The desired colors or tokens to customize. |
| Base preset | Yes | A supported built-in preset, such as `dark`. |
| Theme slug | If creating | The filename/identifier used to select the custom theme. |

## Workflow

1. Locate or create the theme JSON in the global themes directory. Themes are global, not project-scoped.
2. Set the theme name, a built-in base preset, and an overrides map containing only the intended color tokens.
3. Validate that the JSON is well-formed and token names and values follow the host's supported theme format.
4. Select the theme as `custom:<slug>` and verify the intended appearance. Theme files are hot-reloaded when changed.

## Validation

- [ ] The file is in the global themes directory and parses as JSON.
- [ ] It uses a built-in base preset and a valid overrides map.
- [ ] The selected `custom:<slug>` matches the theme identifier.

## Common Pitfalls

| Pitfall | Solution |
|---------|----------|
| Treating themes as project-scoped | Keep themes in the global themes directory. |
| Using a response style to change colors | Use a theme for color tokens and an output style for response behavior. |
| Replacing the whole palette unnecessarily | Start from a built-in preset and override only the desired tokens. |
| Selecting the wrong custom theme | Match the selector slug to the theme file/name. |

## Generate the file

This skill bundles `scripts/scaffold.py`, which writes a theme: a base preset plus a color-token overrides map into the installing project's `.agents/` directory, so the plugin's convention becomes a real file without hand-copying a template. The script is loaded only when you need it; nothing here has to be read first.

1. Collect the inputs above. Ask only for what is missing.
2. See what a real file looks like: `python scripts/scaffold.py --list-examples`, then `python scripts/scaffold.py --example dracula.json` writes the documented sample verbatim.
3. Or start from a blank skeleton: `python scripts/scaffold.py --name my-theme --description "What it is for" --dry-run`
4. Apply by dropping `--dry-run`. Add `--scope global` for `~/.agents`, or `--root <dir>` for an explicit `.agents` directory.
5. Edit any TODO text, then run the Validation checklist.

The script never overwrites an existing file without `--force`, rejects names that are not lowercase-hyphen, and refuses any target outside the chosen `.agents` directory. It needs only Python 3.

## References

See the plugin README for the directory overview.

- [Themes reference](./references/themes.md)
