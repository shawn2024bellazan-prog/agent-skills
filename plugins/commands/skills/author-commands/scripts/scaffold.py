#!/usr/bin/env python3
"""Scaffold "command" files under <root>/commands in the installing project.

Stdlib only. Two modes, run from the project that should receive the file:

  Blank skeleton:   python scripts/scaffold.py --name my-entry --description "What it is for"
  Documented sample: python scripts/scaffold.py --list-examples
                     python scripts/scaffold.py --example <name>

--example writes the sample exactly as the documentation shows it, so you can see
what a real file looks like before writing your own. Preview anything with --dry-run.
Existing files are never overwritten without --force.
Exit codes: 0 ok, 2 invalid input, 3 target already exists.
"""
import argparse
import re
import sys
from pathlib import Path

KIND = "command"
SUBDIR = "commands"
LAYOUT = "file"      # file: <SUBDIR>/<name><EXT>   folder: <SUBDIR>/<name>/<ENTRY>   single: <SUBDIR>/<ENTRY>
EXT = ".md"
ENTRY = ""
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
EXAMPLES = Path(__file__).resolve().parent.parent / "assets" / "examples"
REFERENCES = Path(__file__).resolve().parent.parent / "references"
TEMPLATES = Path(__file__).resolve().parent.parent / "assets" / "templates"


TEMPLATE = r"""---
@@ARG_HINT@@@@ALLOWED_TOOLS@@description: @@DESCRIPTION@@
---

TODO: optionally start with a !`shell command $ARGUMENTS` line; its output is injected into the prompt before the agent sees it.

Describe the task for /@@NAME@@ here. $ARGUMENTS holds whatever follows the command name.

1. TODO
"""


def fail(msg, code=2):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def render(args):
    title = args.name.replace("-", " ").title() if args.name else KIND
    desc = args.description or f"TODO: describe this {KIND}"
    paths = ("paths:\n" + "".join(f'  - "{p}"\n' for p in args.paths)) if args.paths else ""
    out = TEMPLATE
    for token, value in {
        "@@NAME@@": args.name or "",
        "@@TITLE@@": title,
        "@@DESCRIPTION@@": desc,
        "@@RULE_FRONTMATTER@@": f"---\n{paths}---\n\n" if paths else "",
        "@@ARG_HINT@@": f"argument-hint: {args.arg_hint}\n" if args.arg_hint else "",
        "@@ALLOWED_TOOLS@@": f"allowed-tools: {args.allowed_tools}\n" if args.allowed_tools else "",
        "@@TOOLS@@": args.tools,
        "@@KEEP_CODING@@": "false" if args.no_keep_coding else "true",
        "@@BASE@@": args.base,
    }.items():
        out = out.replace(token, value)
    return out


def list_examples():
    return sorted(p.relative_to(EXAMPLES).as_posix() for p in EXAMPLES.rglob("*") if p.is_file()) if EXAMPLES.is_dir() else []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help="lowercase-hyphen name, e.g. my-entry (blank skeleton mode)")
    ap.add_argument("--description", help="one-sentence description used in frontmatter")
    ap.add_argument("--example", help="write a documented sample verbatim (see --list-examples)")
    ap.add_argument("--list-examples", action="store_true", help="list bundled documented samples and exit")
    ap.add_argument("--show-references", action="store_true",
                    help="list the mirrored references/ tree and exit (progressive disclosure)")
    ap.add_argument("--template", action="store_true",
                    help="write a customisable template from assets/templates/ (use with --name)")
    ap.add_argument("--scope", choices=["project", "global"], default="project",
                    help="project: ./.agents  |  global: ~/.agents (default: project)")
    ap.add_argument("--root", help="explicit .agents directory; overrides --scope")
    ap.add_argument("--paths", action="append", help="glob that gates a rule (repeatable)")
    ap.add_argument("--arg-hint", help="argument hint for a command, e.g. <issue-number>")
    ap.add_argument("--allowed-tools", help="allowed-tools value for a command, e.g. 'Bash(gh issue view *)'")
    ap.add_argument("--tools", default="Read, Grep, Glob", help="tools for an agent")
    ap.add_argument("--no-keep-coding", action="store_true", help="output style: drop default coding instructions")
    ap.add_argument("--base", choices=["dark", "light"], default="dark", help="theme base preset")
    ap.add_argument("--force", action="store_true", help="overwrite existing files")
    ap.add_argument("--dry-run", action="store_true", help="print targets and content, write nothing")
    args = ap.parse_args()

    if args.list_examples:
        found = list_examples()
        print("\n".join(found) if found else "(no bundled examples)")
        return
    if args.show_references:
        if REFERENCES.is_dir():
            files = sorted(p.relative_to(REFERENCES).as_posix()
                           for p in REFERENCES.rglob("*") if p.is_file())
            print("\n".join(files) if files else "(no reference files)")
        else:
            print("(no references/ directory)")
        return

    if args.template:
        if not TEMPLATES.is_dir():
            fail("no assets/templates/ directory in this plugin")
        tmpl_files = sorted(p for p in TEMPLATES.rglob("*") if p.is_file())
        if not tmpl_files:
            fail("no template files found in assets/templates/")
        # Pick the first template file (or one matching --name if given)
        chosen = tmpl_files[0]
        if args.name:
            candidates = [f for f in tmpl_files if args.name in f.stem]
            if candidates:
                chosen = candidates[0]
        content = chosen.read_text(encoding="utf-8")
        if args.name:
            content = content.replace("@@NAME@@", args.name)
        if args.description:
            content = content.replace("@@DESCRIPTION@@", args.description)
        # Determine target using same LAYOUT logic as blank skeleton
        base = Path(args.root).expanduser() if args.root else (
            Path.home() / ".agents" if args.scope == "global" else Path.cwd() / ".agents")
        base_r = base.resolve()
        if LAYOUT == "file":
            if not args.name:
                fail("--name is required with --template")
            target = base / SUBDIR / f"{args.name}{EXT}"
        elif LAYOUT == "folder":
            if not args.name:
                fail("--name is required with --template")
            target = base / SUBDIR / args.name / (ENTRY or chosen.name)
        else:  # single
            target = base / SUBDIR / (ENTRY or chosen.name)
        if base_r not in target.resolve().parents:
            fail("resolved target escapes the .agents directory")
        if args.dry_run:
            print(f"[dry-run] would write {target}\n---\n{content}\n")
            return
        if target.exists() and not args.force:
            fail(f"{target} already exists (use --force to overwrite)", 3)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        print(f"wrote {target}")
        return

    base = Path(args.root).expanduser() if args.root else (
        Path.home() / ".agents" if args.scope == "global" else Path.cwd() / ".agents")
    base_r = base.resolve()

    # (target, content) pairs to write
    jobs = []
    if args.example:
        rel = Path(args.example)
        src = (EXAMPLES / rel).resolve()
        if EXAMPLES.resolve() not in src.parents and src != EXAMPLES.resolve():
            fail("example path escapes the examples directory")
        if not src.exists():
            fail(f"unknown example '{args.example}'. Available: {', '.join(list_examples()) or 'none'}")
        files = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file())
        for f in files:
            jobs.append((base / SUBDIR / f.relative_to(EXAMPLES), f.read_text(encoding="utf-8")))
    else:
        if LAYOUT == "single":
            args.name = ENTRY
            target = base / SUBDIR / ENTRY
        else:
            if not args.name:
                fail("--name is required (or use --example / --list-examples)")
            if len(args.name) > 64 or not NAME_RE.match(args.name):
                fail("--name must be lowercase letters, digits and single hyphens, at most 64 characters")
            target = base / SUBDIR / (f"{args.name}{EXT}" if LAYOUT == "file" else f"{args.name}/{ENTRY}")
        jobs.append((target, render(args)))

    for target, _ in jobs:
        if base_r not in target.resolve().parents:
            fail("resolved target escapes the .agents directory")
    if not args.dry_run and not args.force:
        for target, _ in jobs:
            if target.exists():
                fail(f"{target} already exists (use --force to overwrite)", 3)
    for target, content in jobs:
        if args.dry_run:
            print(f"[dry-run] would write {target}\n---\n{content}\n")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            print(f"wrote {target}")


if __name__ == "__main__":
    main()
