#!/usr/bin/env python3
"""Scaffold one "workflow" entry under <root>/workflows in the installer's project.

Stdlib only. Run from the project that should receive the file:

    python scripts/scaffold.py --name my-entry --description "What it is for"

Preview first with --dry-run. An existing file is never overwritten without --force.
Exit codes: 0 ok, 2 invalid input, 3 target already exists.
"""
import argparse
import re
import sys
from pathlib import Path

KIND = "workflow"
SUBDIR = "workflows"
LAYOUT = "file"      # file: <SUBDIR>/<name><EXT>   folder: <SUBDIR>/<name>/<ENTRY>   single: <SUBDIR>/<ENTRY>
EXT = ".js"
ENTRY = ""
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

TEMPLATE = r"""// @@NAME@@ - dynamic workflow script
// @@DESCRIPTION@@
//
// Stub only. No workflow sample was captured in the source documentation, so the
// API calls are left to fill in from the host's current workflow docs.

module.exports = {};
"""


def fail(msg, code=2):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def render(args):
    title = args.name.replace("-", " ").title() if args.name else KIND
    desc = args.description or f"TODO: describe this {KIND}"
    out = TEMPLATE
    paths = ""
    if args.paths:
        paths = "paths:\n" + "".join(f'  - "{p}"\n' for p in args.paths)
    fm_paths = f"---\n{paths}---\n\n" if paths else ""
    for token, value in {
        "@@NAME@@": args.name or "",
        "@@TITLE@@": title,
        "@@DESCRIPTION@@": desc,
        "@@RULE_FRONTMATTER@@": fm_paths,
        "@@ARG_HINT@@": f"argument-hint: {args.arg_hint}\n" if args.arg_hint else "",
        "@@TOOLS@@": args.tools,
        "@@KEEP_CODING@@": "false" if args.no_keep_coding else "true",
        "@@BASE@@": args.base,
    }.items():
        out = out.replace(token, value)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    if LAYOUT != "single":
        ap.add_argument("--name", required=True, help="lowercase-hyphen name, e.g. my-entry")
    ap.add_argument("--description", help="one-sentence description used in frontmatter")
    ap.add_argument("--scope", choices=["project", "global"], default="project",
                    help="project: ./.agents  |  global: ~/.agents (default: project)")
    ap.add_argument("--root", help="explicit .agents directory; overrides --scope")
    ap.add_argument("--paths", action="append", help="glob that gates a rule (repeatable)")
    ap.add_argument("--arg-hint", help="argument hint for a command, e.g. <issue-number>")
    ap.add_argument("--tools", default="Read, Grep, Glob", help="tools for an agent")
    ap.add_argument("--no-keep-coding", action="store_true", help="output style: drop default coding instructions")
    ap.add_argument("--base", choices=["dark", "light"], default="dark", help="theme base preset")
    ap.add_argument("--force", action="store_true", help="overwrite an existing file")
    ap.add_argument("--dry-run", action="store_true", help="print the target and content, write nothing")
    args = ap.parse_args()
    if LAYOUT == "single":
        args.name = ENTRY

    if LAYOUT != "single" and (len(args.name) > 64 or not NAME_RE.match(args.name)):
        fail("--name must be lowercase letters, digits and single hyphens, at most 64 characters")

    base = Path(args.root).expanduser() if args.root else (
        Path.home() / ".agents" if args.scope == "global" else Path.cwd() / ".agents")
    if LAYOUT == "file":
        target = base / SUBDIR / f"{args.name}{EXT}"
    elif LAYOUT == "folder":
        target = base / SUBDIR / args.name / ENTRY
    else:
        target = base / SUBDIR / ENTRY if SUBDIR else base / ENTRY
    base_r, target_r = base.resolve(), target.resolve()
    if base_r not in target_r.parents:
        fail("resolved target escapes the .agents directory")

    content = render(args)
    if args.dry_run:
        print(f"[dry-run] would write {target}\n---\n{content}")
        return
    if target.exists() and not args.force:
        fail(f"{target} already exists (use --force to overwrite)", 3)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
