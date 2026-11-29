#!/usr/bin/env python3
"""Structural self-check for the reflect skill."""
import sys
from pathlib import Path

SKILL = "reflect"
BASE = Path(__file__).resolve().parent.parent
REQUIRED = ["SKILL.md", "assets/request.json", f"references/{SKILL}.md", "scripts/validate.py"]
failures = []
for rel in REQUIRED:
    if not (BASE / rel).exists():
        failures.append(f"missing: {rel}")
skill_md = BASE / "SKILL.md"
if skill_md.exists():
    text = skill_md.read_text(encoding="utf-8")
    if "name: reflect" not in text:
        failures.append("SKILL.md missing 'name: reflect' in frontmatter")
    if "load_skill(" not in text:
        failures.append("SKILL.md missing load_skill() Invocation Card")
if failures:
    for f in failures:
        print(f"FAIL: {f}", file=sys.stderr)
    sys.exit(1)
print(f"PASS: {SKILL}")
