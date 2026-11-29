---
name: author-rules
description: "Author topic-scoped AGENTS rules for project or global use. Use when creating or splitting rules in .claude/rules; use settings, hooks, or permissions when behavior must be enforced rather than guided."
---

# Rules

## Purpose

Write focused, maintainable AGENTS rules and choose when they load, without presenting guidance as deterministic enforcement.

## When to Use

- Adding project or global topic-specific rules.
- Splitting long instructions into focused rule files.
- Scoping a rule to matching file paths with frontmatter globs.

## When Not to Use

- Enforcing behavior that must be deterministic; use the relevant hooks or permissions.
- Writing a single focused slash command or multi-step skill.

## Inputs

| Input | Required | Description |
|-------|----------|-------------|
| Rule topic | Yes | The single concern the rule should address. |
| Scope | If known | Project-shared or global/personal; discover current conventions if unspecified. |
| Applicable paths | No | File patterns that should cause a scoped rule to load. |

## Workflow

1. Choose project `.claude/rules/` or global `~/.claude/rules/` based on whether the guidance is shared.
2. Keep one topic per file and use a descriptive filename.
3. Add `paths:` globs when the rule should load only for matching files; omit them when it should load at session start.
4. Write concise, checkable guidance. If the main instructions file approaches 200 lines, consider splitting topic-specific guidance into rules.
5. Use hooks or permissions instead when a requirement needs enforcement rather than model guidance.

## Validation

- [ ] The rule is in the intended scope and addresses one topic.
- [ ] Any `paths:` patterns match the intended files.
- [ ] Requirements that need deterministic enforcement are not represented as a rule alone.

## Common Pitfalls

| Pitfall | Solution |
|---------|----------|
| Treating a rule as guaranteed enforcement | Use hooks or permissions for guarantees. |
| Adding an overly broad path pattern | Scope the rule to the smallest relevant set of files. |
| Combining unrelated topics in one file | Split the content into focused rule files. |
| Using global rules for team requirements | Put shared rules in the project configuration. |

## Generate the file

This skill bundles `scripts/scaffold.py`, which writes a topic rule file (optionally gated by --paths globs) into the installing project's `.agents/` directory, so the plugin's convention becomes a real file without hand-copying a template. The script is loaded only when you need it; nothing here has to be read first.

1. Collect the inputs above. Ask only for what is missing.
2. See what a real file looks like: `python scripts/scaffold.py --list-examples`, then `python scripts/scaffold.py --example testing.md` writes the documented sample verbatim.
3. Or start from a blank skeleton: `python scripts/scaffold.py --name my-rule --description "What it is for" --dry-run`
4. Apply by dropping `--dry-run`. Add `--scope global` for `~/.agents`, or `--root <dir>` for an explicit `.agents` directory.
5. Edit any TODO text, then run the Validation checklist.

The script never overwrites an existing file without `--force`, rejects names that are not lowercase-hyphen, and refuses any target outside the chosen `.agents` directory. It needs only Python 3.

## References

See the plugin README for the directory overview.

- [API design rule](./references/api-design.md)
- [Global rules](./references/global.md)
- [Testing rule](./references/testing.md)
