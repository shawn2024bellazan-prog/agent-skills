#!/usr/bin/env bash
# Builds ./marketplace-template in the current folder, checks it, then generates
# a sample marketplace in a temporary folder to prove the template works.
# It changes nothing on GitHub and installs nothing.
set -euo pipefail
kit="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="$PWD/marketplace-template"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
[ ! -e "$out" ] || { echo "error: $out already exists; move it or delete it first"; exit 3; }

echo "1/4 Getting the source plugins"
git clone --quiet --depth 1 --branch feat/scaffold-scripts https://github.com/shawn2024bellazan-prog/agent-skills "$work/source"
case "$(git -C "$work/source" rev-parse HEAD)" in
  d5788ff*) ;;
  *) echo "note: the branch has moved since this kit was written (expected d5788ff)" ;;
esac

echo "2/4 Assembling the template"
python3 "$kit/assemble.py" "$work/source" "$out"

echo "3/4 Building and checking it"
manager="$out/plugins/marketplace/skills/manage-marketplace/scripts/marketplace.py"
python3 "$manager" build --root "$out"
python3 "$manager" check --root "$out"

echo "4/4 Generating a sample marketplace with one new plugin"
python3 "$manager" new --root "$out" --name sample-agent-skills --owner Tooensure \
  --description "Sample generated from the template." --to "$work/sample"
python3 "$work/sample/.agents/skills/manage-marketplace/scripts/marketplace.py" add --root "$work/sample" \
  --plugin release-notes --description "Writes release notes." \
  --values "$out/plugins/skills/skills/create-skill/references/request.example.json"

echo
echo "DONE: $out"
