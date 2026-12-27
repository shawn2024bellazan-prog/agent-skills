#!/usr/bin/env python3
"""I check skill folders against the marketplace laws and write nothing.

  python3 scripts/check_skill.py SKILL_FOLDER ...

Exit codes: 0 every skill passed, 1 at least one failed.
"""
import json
import re
import sys
from pathlib import Path

TOKEN = re.compile(r"\{\{(!?)([a-z][a-z0-9_]*)\}\}")
LINK = re.compile(r"\]\(([^)#\s]+)[^)]*\)")
MACHINE_PATH = re.compile(r"(?<![A-Za-z])[A-Z]:\\")


def check(skill):
    skill, bad = Path(skill).resolve(), []
    entry = skill / "SKILL.md"
    if not entry.is_file():
        return ["SKILL.md is missing"]
    head = re.match(r"---\n(.*?)\n---\n", entry.read_text(encoding="utf-8").replace("\r\n", "\n"), re.S)
    if not head:
        return ["SKILL.md has no frontmatter"]
    meta = dict(re.findall(r"^([a-z-]+):\s*(.*)$", head[1], re.M))
    description = meta.get("description", "").strip().strip('"')
    if meta.get("name", "").strip('"') != skill.name:
        bad.append("frontmatter name differs from the folder name")
    if not 1 <= len(description) <= 1024 or re.search(r"[<>]", description):
        bad.append("description must be 1 to 1024 characters with no angle brackets")
    if "use " not in description.lower():
        bad.append("description never says when to use the skill")
    if not any((skill / "scripts").glob("*.py")):
        bad.append("no script: every skill must run by hand")
    if not any(p.is_file() for p in (skill / "assets").rglob("*")):
        bad.append("no assets: every skill is template-driven")

    for page in [entry, *(skill / "references").rglob("*.md")]:
        text = page.read_text(encoding="utf-8")
        where = page.relative_to(skill)
        if MACHINE_PATH.search(text):
            bad.append(f"{where} contains a path from one machine")
        if "TODO" in text:
            bad.append(f"{where} still has a TODO")
        for link in LINK.findall(re.sub(r"```.*?```", "", text, flags=re.S)):
            if "://" not in link and not (page.parent / link).exists():
                bad.append(f"{where} links to a missing file: {link}")

    model_file = skill / "assets" / "model.json"
    if model_file.is_file():
        try:
            model = json.loads(model_file.read_text(encoding="utf-8"))
            inputs = model["inputs"]
            known = set(inputs) | {n + "_title" for n, s in inputs.items() if s.get("slug")}
            used = set()
            for item in model["files"]:
                text = item["target"]
                if not item.get("self"):
                    text += (skill / "assets" / "templates" / item["template"]).read_text(encoding="utf-8")
                used |= {name for escaped, name in TOKEN.findall(text) if not escaped}
            bad += [f"template uses an undeclared input: {n}" for n in sorted(used - known)]
            bad += [f"input is never used: {n}" for n in inputs if not {n, n + "_title"} & used]
        except (OSError, ValueError, KeyError, TypeError) as error:
            bad.append(f"assets/model.json is not usable: {error}")
    return bad


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    failed = False
    for skill in sys.argv[1:]:
        bad = check(skill)
        failed |= bool(bad)
        print(f"{'FAIL' if bad else 'PASS'} {Path(skill).name}")
        for line in bad:
            print(f"  - {line}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
