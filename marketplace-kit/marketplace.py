#!/usr/bin/env python3
"""I render a whole marketplace from one file: marketplace.model.json.

  marketplace.py list                     show the plugins and their skills
  marketplace.py build                    write every generated file
  marketplace.py check                    compare disk with the model; writes nothing
  marketplace.py add  --plugin P --description D --values skill.json
      create-plugin makes the plugin, create-skill makes its first skill
  marketplace.py new  --name N --owner O --description D --to DIR [--plugins a,b]

I look for the model in the current folder and its parents, or in --root.
Exit codes: 0 ok, 1 check failed, 2 invalid input, 3 target already exists.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import check_skill

ASSETS = Path(__file__).resolve().parent.parent / "assets"
MODEL = "marketplace.model.json"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# Every marketplace carries these, so it can create skills, then plugins, and rebuild itself.
# They sit in a plugin when the marketplace sells them, otherwise in .agents/skills.
BUILDERS = ["create-skill", "create-plugin", "author-skills", "manage-marketplace"]


def fail(message, code=2):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(code)


def load(root):
    try:
        model = json.loads((root / MODEL).read_text(encoding="utf-8"))
        names = [p["name"] for p in model["plugins"]]
        for key in ("name", "display_name", "owner", "description", "hosts"):
            model[key]
        for p in model["plugins"]:
            if not re.fullmatch(r"\d+\.\d+\.\d+", p["version"]) or not p["description"]:
                fail(f"plugin {p['name']} needs a description and a version like 0.1.0")
    except (OSError, ValueError, KeyError, TypeError) as error:
        fail(f"{MODEL} is not usable: {error!r}")
    if len(set(names)) != len(names) or not all(SLUG.fullmatch(n) for n in [model["name"], *names]):
        fail("names must be unique, lowercase and hyphenated")
    return model


def fill(node, values):
    """Text gets its {{tokens}} replaced; a string that is only a token becomes the value itself."""
    if isinstance(node, dict):
        return {k: fill(v, values) for k, v in node.items()}
    if isinstance(node, list):
        return [fill(v, values) for v in node]
    if isinstance(node, str):
        whole = re.fullmatch(r"\{\{(\w+)\}\}", node)
        return values[whole[1]] if whole else re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m[1]]), node)
    return node


def template(name):
    return (ASSETS / "templates" / name).read_text(encoding="utf-8")


def as_json(name, values):
    return json.dumps(fill(json.loads(template(name)), values), indent=2, ensure_ascii=False) + "\n"


def skills_of(root, plugin):
    return sorted(p.parent for p in (root / "plugins" / plugin / "skills").glob("*/SKILL.md"))


def private_skills(root):
    return sorted(p.parent for p in (root / ".agents" / "skills").glob("*/SKILL.md"))


def find_skill(root, name):
    found = [*(root / "plugins").glob(f"*/skills/{name}/SKILL.md"), *(root / ".agents" / "skills").glob(f"{name}/SKILL.md")]
    return found[0].parent if found else None


def render(root, model):
    """I return {relative path: text} for every generated file."""
    out = {}
    cells = lambda text: text.replace("|", "\\|")
    base = {k: v for k, v in model.items() if isinstance(v, str)}
    base["plugins"] = [{"name": p["name"], "source": f"./plugins/{p['name']}", "description": p["description"]}
                       for p in model["plugins"]]
    for host in model["hosts"]:
        out[host["catalog"]] = as_json(host["template"], base)
        for p in model["plugins"]:
            if host.get("manifest"):
                out[f"plugins/{p['name']}/{host['manifest']}"] = as_json("plugin.json.template", p)
    text = dict(base)
    text["plugin_count"] = len(model["plugins"])
    text["plugin_table"] = "\n".join(
        f"| [{p['name']}](plugins/{p['name']}/) | {', '.join(f'`{s.name}`' for s in skills_of(root, p['name']))} | {cells(p['description'])} |"
        for p in model["plugins"])
    builders = [(n, find_skill(root, n)) for n in BUILDERS]
    text["builder_table"] = "\n".join(f"| `{n}` | `{p.relative_to(root).as_posix()}` |" for n, p in builders if p)
    text["manager"] = next((p.relative_to(root).as_posix() for n, p in builders if n == "manage-marketplace" and p), "")
    text["host_table"] = "\n".join(f"| {h['name']} | `{h['catalog']}` |" for h in model["hosts"])
    for name in ("README.md", "AGENTS.md"):
        out[name] = fill(template(name + ".template"), text)
    engine = (ASSETS / "shared" / "scaffold.py").read_text(encoding="utf-8")
    checker = Path(check_skill.__file__).read_text(encoding="utf-8")
    for skill in [*(s for p in model["plugins"] for s in skills_of(root, p["name"])), *private_skills(root)]:
        where = skill.relative_to(root).as_posix() + "/scripts/"
        if (skill / "assets" / "model.json").is_file():
            out[where + "scaffold.py"] = engine
        if skill.name == "author-skills":
            out[where + "check_skill.py"] = checker
    return out


def build(root):
    files = render(root, load(root))
    changed = 0
    for name, text in files.items():
        path = root / name
        if not path.is_file() or path.read_bytes() != text.encode():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            changed += 1
    print(f"BUILT {len(files)} files, {changed} changed")


def check(root):
    model, bad = load(root), []
    for name, text in render(root, model).items():
        path = root / name
        if not path.is_file():
            bad.append(f"{name} is missing: run build")
        elif path.read_text(encoding="utf-8") != text:
            bad.append(f"{name} differs from the model: run build")
    declared = {p["name"] for p in model["plugins"]}
    folders = {p.name for p in (root / "plugins").glob("*") if p.is_dir()}
    bad += [f"plugins/{n} is declared but missing" for n in sorted(declared - folders)]
    bad += [f"plugins/{n} is not declared in {MODEL}" for n in sorted(folders - declared)]
    bad += [f"{n} is required in every marketplace" for n in BUILDERS if not find_skill(root, n)]
    seen, count = {}, 0
    private = private_skills(root)
    for plugin in [*sorted(declared & folders), None]:
        found = skills_of(root, plugin) if plugin else private
        if plugin and not found:
            bad.append(f"plugins/{plugin} has no skill")
        if plugin and not (root / "plugins" / plugin / "README.md").is_file():
            bad.append(f"plugins/{plugin} has no README.md")
        for skill in found:
            count += 1
            home = plugin or ".agents"
            if skill.name in seen:
                bad.append(f"{skill.name} exists in both {seen[skill.name]} and {home}")
            seen[skill.name] = home
            bad += [f"{home}/{skill.name}: {line}" for line in check_skill.check(skill)]
    print(f"{'FAIL' if bad else 'PASS'} {model['name']}: {len(declared)} plugins, {count} skills ({len(private)} private), {len(model['hosts'])} hosts")
    for line in bad:
        print(f"  - {line}")
    return int(bool(bad))


def save(root, model):
    (root / MODEL).write_text(json.dumps(model, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def add(root, args):
    """I run create-plugin for the plugin, create-skill for its first skill, then register both."""
    model = load(root)
    if not args.plugin or not args.description or not args.values:
        fail("add needs --plugin, --description and --values")
    if not SLUG.fullmatch(args.plugin):
        fail("--plugin must be lowercase and hyphenated")
    folder = root / "plugins" / args.plugin
    if folder.exists() or args.plugin in [p["name"] for p in model["plugins"]]:
        fail(f"plugin {args.plugin} already exists", 3)
    makers = [find_skill(root, n) for n in ("create-plugin", "create-skill")]
    if not all(makers):
        fail("create-plugin or create-skill is missing")
    jobs = [(makers[1], ["--values", str(Path(args.values).resolve()), "--root", str(folder)]),
            (makers[0], ["--name", args.plugin, "--summary", args.description, "--root", str(root)])]
    for write in ([], ["--write"]):  # both must preview cleanly before either writes
        for maker, inputs in jobs:
            done = subprocess.run([sys.executable, str(maker / "scripts" / "scaffold.py"), *inputs, *write],
                                  stdout=None if write else subprocess.DEVNULL)
            if done.returncode:
                sys.exit(done.returncode)
    model["plugins"].append({"name": args.plugin, "version": "0.1.0", "description": args.description})
    save(root, model)
    build(root)
    return check(root)


def new(root, args):
    """I generate a separate marketplace from this one."""
    model = load(root)
    if not args.name or not args.owner or not args.description or not args.to:
        fail("new needs --name, --owner, --description and --to")
    if not SLUG.fullmatch(args.name):
        fail("--name must be lowercase and hyphenated")
    target = Path(args.to).expanduser().resolve()
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        fail(f"{target} is not empty", 3)
    if root == target or root in target.parents:
        fail("--to must be outside this marketplace")
    have = [p["name"] for p in model["plugins"]]
    want = [p for p in (args.plugins or "").split(",") if p]
    if set(want) - set(have):
        fail(f"unknown plugins: {', '.join(sorted(set(want) - set(have)))}")
    target.mkdir(parents=True, exist_ok=True)
    for name in ("LICENSE", "PROVENANCE.md", ".gitignore"):
        if (root / name).is_file():
            shutil.copy(root / name, target / name)
    for name in dict.fromkeys(want):
        shutil.copytree(root / "plugins" / name, target / "plugins" / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in BUILDERS:
        if not find_skill(target, name):
            shutil.copytree(find_skill(root, name), target / ".agents" / "skills" / name, ignore=shutil.ignore_patterns("__pycache__"))
    model.update(name=args.name, owner=args.owner, description=args.description,
                 display_name=args.display_name or args.name.replace("-", " ").title(),
                 plugins=[p for p in model["plugins"] if p["name"] in want])
    save(target, model)
    build(target)
    return check(target)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("operation", choices=["list", "build", "check", "add", "new"])
    for flag in ("root", "plugin", "name", "owner", "display-name", "description", "values", "to", "plugins"):
        ap.add_argument("--" + flag)
    args = ap.parse_args()
    start = Path(args.root or ".").resolve()
    root = next((p for p in [start, *start.parents] if (p / MODEL).is_file()), None)
    if root is None:
        fail(f"no {MODEL} here or in a parent folder")
    if args.operation == "list":
        for p in load(root)["plugins"]:
            print(f"{p['name']} {p['version']}: {', '.join(s.name for s in skills_of(root, p['name']))}")
        return 0
    if args.operation == "build":
        return build(root) or 0
    if args.operation == "check":
        return check(root)
    return (add if args.operation == "add" else new)(root, args)


if __name__ == "__main__":
    sys.exit(main())
