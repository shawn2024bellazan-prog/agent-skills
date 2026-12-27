#!/usr/bin/env python3
"""I turn ../assets/model.json plus ../assets/templates/ into finished files.

The model declares the inputs and the files; the templates hold the structure.
This script is the same in every skill, so changing a skill means changing its
model or templates, never this file.

  python3 scripts/scaffold.py --describe               show the inputs as JSON
  python3 scripts/scaffold.py --list-examples          list bundled samples
  python3 scripts/scaffold.py --example NAME           print one sample
  python3 scripts/scaffold.py --INPUT VALUE ...        preview; writes nothing
  python3 scripts/scaffold.py --values in.json --write create the files

Exit codes: 0 ok, 2 invalid input, 3 target already exists.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TOKEN = re.compile(r"\{\{(!?)([a-z][a-z0-9_]*)\}\}")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def fail(message, code=2):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(code)


def fill(text, values, where):
    """{{x}} becomes the value of x. {{!x}} becomes the literal text {{x}}."""
    def swap(match):
        if match[1]:
            return "{{" + match[2] + "}}"
        if match[2] not in values:
            fail(f"{where} uses an undeclared input: {match[2]}")
        return values[match[2]]
    return TOKEN.sub(swap, text)


def one(name, spec, value):
    value = str(value)
    if "\n" in value or "\r" in value:
        fail(f"--{name.replace('_', '-')} must be a single line")
    if spec.get("slug") and (len(value) > 64 or not SLUG.fullmatch(value)):
        fail(f"--{name.replace('_', '-')} must be lowercase letters, digits and single hyphens, at most 64 characters")
    if spec.get("choices") and value not in spec["choices"]:
        fail(f"--{name.replace('_', '-')} must be one of: {', '.join(spec['choices'])}")
    return json.dumps(value, ensure_ascii=False)[1:-1] if spec.get("quoted") else value


def resolve(model, given):
    """I turn raw inputs into the text that each token stands for."""
    values = {}
    for name, spec in model["inputs"].items():
        raw = given.get(name)
        if raw in (None, "", []):
            raw = spec.get("default")
        if raw in (None, "", []):
            if spec.get("required"):
                fail(f"--{name.replace('_', '-')} is required: {spec['help']}")
            values[name] = ""
            continue
        if spec.get("list"):
            items = [one(name, spec, v) for v in (raw if isinstance(raw, list) else [raw])]
            line = spec.get("item", "- {{value}}\n")
            text = spec.get("join", "").join(line.replace("{{value}}", v).replace("{{n}}", str(i)) for i, v in enumerate(items, 1))
        else:
            text = one(name, spec, raw)
        values[name] = spec.get("wrap", "{{value}}").replace("{{value}}", text)
        if spec.get("slug"):
            values[name + "_title"] = text.replace("-", " ").capitalize()
    return values


def main():
    model = json.loads((ASSETS / "model.json").read_text(encoding="utf-8"))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--describe", action="store_true", help="print the model and exit")
    ap.add_argument("--list-examples", action="store_true")
    ap.add_argument("--example", metavar="NAME")
    ap.add_argument("--values", metavar="FILE", help="JSON object holding the inputs")
    ap.add_argument("--host", help="host folder name: agents writes to .agents, claude to .claude")
    ap.add_argument("--scope", choices=["project", "global"])
    ap.add_argument("--root", help="exact folder to write into; replaces --host and --scope")
    ap.add_argument("--write", action="store_true", help="create the files; without it I only preview")
    ap.add_argument("--force", action="store_true", help="replace files that exist")
    for name, spec in model["inputs"].items():
        ap.add_argument("--" + name.replace("_", "-"), dest="in_" + name, help=spec["help"].replace("%", "%%"),
                        action="append" if spec.get("list") else "store")
    args = ap.parse_args()

    samples = ASSETS / "examples"
    names = sorted(p.relative_to(samples).as_posix() for p in samples.rglob("*") if p.is_file())
    if args.describe:
        return print(json.dumps(model, indent=2, ensure_ascii=False))
    if args.list_examples:
        return print("\n".join(names) or "(no examples)")
    if args.example:
        if args.example not in names:
            fail(f"unknown example. Available: {', '.join(names) or 'none'}")
        return print((samples / args.example).read_text(encoding="utf-8"), end="")

    given = {}
    if args.values:
        try:
            given = json.loads(Path(args.values).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            fail(f"cannot read --values: {error}")
        if not isinstance(given, dict) or set(given) - set(model["inputs"]):
            fail(f"--values must be a JSON object with only these inputs: {', '.join(model['inputs']) or 'none'}")
    given.update({k[3:]: v for k, v in vars(args).items() if k.startswith("in_") and v is not None})
    values = resolve(model, given)

    if args.root:
        root = Path(args.root).expanduser()
    else:
        host = args.host or model.get("host", "agents")
        if not SLUG.fullmatch(host):
            fail("--host must be a plain name such as agents or claude")
        scope = args.scope or model.get("scope", "project")
        root = (Path.home() if scope == "global" else Path.cwd()) / f".{host}"

    jobs = []
    for entry in model["files"]:
        target = root / fill(entry["target"], values, "target")
        if root.resolve() not in target.resolve().parents:
            fail(f"target leaves the output folder: {target}")
        if entry.get("self"):
            text = Path(__file__).read_text(encoding="utf-8")
        else:
            text = fill((ASSETS / "templates" / entry["template"]).read_text(encoding="utf-8"), values, entry["template"])
        if target.suffix == ".json":
            try:
                json.loads(text)
            except ValueError as error:
                fail(f"{entry['template']} did not produce valid JSON: {error}")
        jobs.append((target, text, entry.get("self")))

    if not args.write:
        for target, text, is_self in jobs:
            print(f"[preview] {target}\n" + ("(a copy of this script)\n" if is_self else text))
        return
    taken = [str(t) for t, _, _ in jobs if t.exists()]
    if taken and not args.force:
        fail("already exists: " + ", ".join(taken), 3)
    for target, text, _ in jobs:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {target}")


if __name__ == "__main__":
    main()
