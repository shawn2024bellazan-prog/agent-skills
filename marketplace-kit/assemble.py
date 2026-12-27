"""Assembles marketplace-template from a copy of agent-skills.

  python3 assemble.py SOURCE_REPO NEW_FOLDER

It only writes inside NEW_FOLDER and stops if that folder exists.
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

if len(sys.argv) != 3:
    sys.exit(__doc__)
SRC = Path(sys.argv[1]).resolve()
S = SRC / 'plugins'
O = Path(sys.argv[2]).resolve()
B = Path(__file__).resolve().parent
if O.exists():
    sys.exit(f'error: {O} already exists; move it or delete it first')
O.mkdir(parents=True)


def w(p, t):
    p = O / p
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(t, encoding='utf-8', newline='\n')


def j(p, d):
    w(p, json.dumps(d, indent=2, ensure_ascii=False) + '\n')


def clean(t):
    t = t.replace('\r\n', '\n')
    t = re.sub(r' \(captures in [^)]*\)', '', t)
    return re.sub(r'C:\\Users\\pmcro\\([^)`\s]*)', lambda m: '~/' + m[1].replace('\\', '/'), t)


def rd(p):
    return clean(p.read_text(encoding='utf-8'))


def r1(t, x, y):
    assert t.count(x) == 1, (x, t.count(x))
    return t.replace(x, y)


N = {"help": "lowercase-hyphen name", "required": True, "slug": True}


def D(h, **k):
    return {"help": h, "required": True, **k}


def f(t, g):
    return [{"template": t, "target": g}]


def model(k):
    return {"kind": k['kind'], "host": k.get('host', 'agents'), "scope": k.get('scope', 'project'),
            "inputs": k['inputs'], "files": k['files']}


fm = '---\n'
perm = lambda verb: {"help": f"permission rule to {verb}, e.g. 'Bash(npm test *)'; repeat for more",
                     "list": True, "quoted": True, "item": '"{{value}}"', "join": ", "}
SK = {
    ('agent-config', 'configure-agent'): dict(
        kind='settings file', host='claude', inputs={"allow": perm('allow'), "deny": perm('deny')},
        files=f('settings.json.template', 'settings.json'),
        t='{\n  "permissions": {\n    "allow": [{{allow}}],\n    "deny": [{{deny}}]\n  }\n}\n',
        ex="--allow 'Bash(npm test *)'"),
    ('agent-memory', 'manage-agent-memory'): dict(
        kind='subagent memory index', inputs={"name": {**N, "help": "name of the subagent that owns the memory"}},
        files=f('MEMORY.md.template', 'agent-memory/{{name}}/MEMORY.md'),
        t='# {{name_title}} memory\n\nSeed file. The subagent writes and maintains this index; it stays short.\n',
        ex='--name code-reviewer'),
    ('agents', 'author-agents'): dict(
        kind='subagent', inputs={
            "name": N, "description": D("when to hand work to this subagent", quoted=True),
            "tools": {"help": "tools it may use", "default": "Read, Grep, Glob"},
            "prompt": D("one instruction for its system prompt; repeat for more", list=True)},
        files=f('agent.md.template', 'agents/{{name}}.md'),
        t=fm + 'name: {{name}}\ndescription: "{{description}}"\ntools: {{tools}}\n---\n\n# {{name_title}}\n\n{{prompt}}',
        ex="--name doc-checker --description 'Checks docs for broken steps' --prompt 'Report each broken step with its file and line'"),
    ('commands', 'author-commands'): dict(
        kind='slash command', inputs={
            "name": N, "description": D("what the command does", quoted=True),
            "argument_hint": {"help": "arguments shown to the user, e.g. '<issue-number>'", "quoted": True,
                              "wrap": 'argument-hint: "{{value}}"\n'},
            "allowed_tools": {"help": "tools it may use, e.g. 'Bash(gh issue view *)'", "wrap": "allowed-tools: {{value}}\n"},
            "step": D("one instruction; use $ARGUMENTS for the user's text; repeat for more", list=True, item="{{n}}. {{value}}\n")},
        files=f('command.md.template', 'commands/{{name}}.md'),
        t=fm + '{{argument_hint}}{{allowed_tools}}description: "{{description}}"\n---\n\n{{step}}',
        ex="--name explain-file --description 'Explains one file' --argument-hint '<path>' --step 'Read $ARGUMENTS' --step 'Explain what it does in plain words'"),
    ('output-styles', 'author-output-styles'): dict(
        kind='output style', inputs={
            "name": N, "description": D("what the style changes", quoted=True),
            "keep_coding": {"help": "keep the default coding instructions", "default": "true", "choices": ["true", "false"]},
            "rule": D("one instruction about how responses read; repeat for more", list=True)},
        files=f('output-style.md.template', 'output-styles/{{name}}.md'),
        t=fm + 'description: "{{description}}"\nkeep-coding-instructions: {{keep_coding}}\n---\n\n# {{name_title}}\n\n{{rule}}',
        ex="--name brief --description 'Short answers first' --rule 'Lead with the answer'"),
    ('projects', 'manage-auto-memory'): dict(
        kind='memory topic file', host='claude', scope='global', inputs={
            "project": D("project folder name exactly as it appears under ~/.claude/projects"),
            "name": {**N, "help": "topic name, e.g. debugging"},
            "description": D("what the topic covers", quoted=True),
            "note": D("one durable fact; repeat for more", list=True)},
        files=f('topic.md.template', 'projects/{{project}}/memory/{{name}}.md'),
        t=fm + 'name: {{name_title}}\ndescription: "{{description}}"\ntype: reference\n---\n\n{{note}}',
        ex="--project my-app --name debugging --description 'Known failures' --note 'Check the port first'"),
    ('rules', 'author-rules'): dict(
        kind='rule', inputs={
            "name": N,
            "paths": {"help": "glob that gates the rule; repeat for more; leave out to load every session", "list": True,
                      "quoted": True, "item": '  - "{{value}}"\n', "wrap": "---\npaths:\n{{value}}---\n\n"},
            "rule": D("one checkable instruction; repeat for more", list=True)},
        files=f('rule.md.template', 'rules/{{name}}.md'), t='{{paths}}# {{name_title}}\n\n{{rule}}',
        ex="--name api-design --paths 'src/api/**/*.ts' --rule 'Validate every request body'"),
    ('themes', 'author-themes'): dict(
        kind='theme', host='claude', scope='global', inputs={
            "name": N, "base": {"help": "preset the theme starts from", "default": "dark", "choices": ["dark", "light"]}},
        files=f('theme.json.template', 'themes/{{name}}.json'),
        t='{\n  "name": "{{name_title}}",\n  "base": "{{base}}",\n  "overrides": {}\n}\n', ex='--name night-shift --base dark'),
    ('workflows', 'author-workflows'): dict(
        kind='workflow outline', inputs={
            "name": N, "description": D("what the workflow delivers"),
            "step": D("one stage and the subagent that owns it; repeat for more", list=True, item="//   {{n}}. {{value}}\n"),
            "done": D("how the workflow knows it is finished")},
        files=f('workflow.js.template', 'workflows/{{name}}.js'),
        t="// {{name}}: {{description}}\n//\n// Stages:\n{{step}}//\n// Done when: {{done}}\n//\n// This is an outline. The source documentation held no workflow sample, so the\n// API calls come from the host's current workflow documentation.\n\nmodule.exports = {};\n",
        ex="--name release-notes --description 'Drafts release notes' --step 'researcher lists merged changes' --step 'writer drafts the notes' --done 'every merged change is mentioned'"),
}
GEN = '''## Generate the file

`scripts/scaffold.py` turns `assets/model.json` and `assets/templates/` into a {kind}. It runs by hand with Python 3 and nothing else.

1. `python3 scripts/scaffold.py --describe` shows the inputs.{exs}
2. Preview: `python3 scripts/scaffold.py {ex}`
3. The same command with `--write` creates it at `{dest}`. `--host claude` or `--host agents` picks the host folder, and `--root DIR` names an exact one.

It never replaces a file without `--force`.

'''


def copy_text(src, dst):
    found = False
    if src.is_dir():
        for p in src.rglob('*'):
            if p.is_file():
                found = True
                w(f'{dst}/{p.relative_to(src).as_posix()}', rd(p))
    return found


for (pl, sk), k in SK.items():
    src, dst = S / pl / 'skills' / sk, f'plugins/{pl}/skills/{sk}'
    for p in sorted((src / 'references').glob('*')):
        if p.is_file():
            w(f'{dst}/references/{p.name}', rd(p))
    has = copy_text(src / 'assets/examples', f'{dst}/assets/examples')
    j(f'{dst}/assets/model.json', model(k))
    w(f"{dst}/assets/templates/{k['files'][0]['template']}", k['t'])
    t = re.sub(r'## Generate the file\n.*?(?=## References)', '', rd(src / 'SKILL.md'), flags=re.S)
    dest = ('~/' if k.get('scope') == 'global' else '') + '.' + k.get('host', 'agents') + '/' + \
        k['files'][0]['target'].replace('{{', '<').replace('}}', '>')
    g = GEN.format(kind=k['kind'], ex=k['ex'], dest=dest,
                   exs=' `--list-examples` and `--example NAME` print real samples.' if has else '')
    w(f'{dst}/SKILL.md', r1(t, '## References', g + '## References'))
    w(f'plugins/{pl}/README.md', rd(S / pl / 'README.md'))

# author-skills: checks and improves
src, a, c = S / 'skills/skills/author-skills', 'plugins/skills/skills/author-skills', 'plugins/skills/skills/create-skill'
for p in (src / 'references').glob('*.md'):
    w(f'{a}/references/{p.name}', rd(p))
copy_text(src / 'assets/examples', f'{c}/assets/examples')
t = rd(src / 'SKILL.md')
t = re.sub(r'^description: .*$', 'description: "Review, edit and improve an existing AGENTS skill: its SKILL.md entrypoint, routing description and supporting files. Use when a skill already exists and needs checking or changing; use create-skill to make a new one and author-commands for a single-file prompt."', t, count=1, flags=re.M)
t = r1(t, 'Create a focused, on-demand AGENTS skill whose description', 'Keep an existing AGENTS skill focused, so that its description')
t = r1(t, '- Creating a skill directory with a `SKILL.md` entrypoint.\n', '- Checking a skill against the marketplace laws.\n')
t = r1(t, '## When Not to Use\n\n', '## When Not to Use\n\n- Creating a new skill; use `create-skill`.\n')
t = re.sub(r'^6\. .*\n7\. .*\n8\. .*\n', '6. Preserve the project and global distinction in the documented subject.\n7. Run `python3 scripts/check_skill.py SKILL_FOLDER` and fix every line it reports.\n', t, flags=re.M)
t = re.sub(r'^- \[ \] Any evaluation or ownership.*\n', '- [ ] `scripts/check_skill.py` prints PASS for the skill.\n', t, flags=re.M)
t = re.sub(r'^\| (Placing AGENTS content under|Adding a project skill without accounting).*\n', '', t, flags=re.M)
t = re.sub(r'## Generate the file\n.*?(?=## References)', '''## Check and record

1. `python3 scripts/check_skill.py SKILL_FOLDER` lists what breaks a law. It changes nothing.
2. `python3 scripts/scaffold.py --skill NAME --verdict change --finding 'What is wrong and where'` previews a review record; `--write` saves it to `.agents/skill-reviews/`.

''', t, flags=re.S)
w(f'{a}/SKILL.md', t)
j(f'{a}/assets/model.json', model(dict(kind='skill review', inputs={
    "skill": {**N, "help": "name of the reviewed skill"},
    "verdict": D("result of the review", choices=["keep", "change", "retire"]),
    "finding": D("one finding with its location; repeat for more", list=True)},
    files=f('review.md.template', 'skill-reviews/{{skill}}.md'))))
w(f'{a}/assets/templates/review.md.template', '# Review of {{skill}}\n\n**Verdict:** {{verdict}}\n\n## Findings\n\n{{finding}}')

# create-skill: the one hand-written creator; everything else can come from it
w(f'{c}/SKILL.md', '''---
name: create-skill
description: "Create a new template-driven skill that runs on its first try: SKILL.md, a model, a template and a script. Use when asked to make, add or start a skill, or when no installed skill does the task; use author-skills to change one that exists and create-plugin for a plugin."
---

# Create a skill

I turn one set of declared inputs into a working skill. The skill I create is built the way I am: a model declares its inputs, a template holds its structure, and the shared script joins them. That is why a skill I create can itself be a creator: `create-plugin` came from `references/create-plugin.request.json`.

## When to Use

- A task will come back and no installed skill does it.
- An ad hoc workflow should become reusable.

## When Not to Use

- The skill exists; use `author-skills`.
- A single prompt with no files is enough; use a command.

## Inputs

| Input | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Lowercase and hyphenated; becomes the folder name. |
| `description` | Yes | What the skill does. |
| `use_when` | Yes | The requests that should trigger it. |
| `artifact` | Yes | What it leaves behind, such as `release note`. |
| `folder` | Yes | Folder the artifact goes in, such as `release-notes`. |
| `file` | No | Path inside that folder. `{{name}}` stands for the artifact's name. Defaults to `{{name}}.md`. |
| `step` | Yes | One decision or action, repeated in order. |
| `check` | Yes | One observable check, repeated. |
| `section` | No | One heading in the artifact, repeated. Defaults to `Result`. |
| `closing` | No | Fixed line under the last heading of every artifact. |

## Workflow

1. I look for an installed skill that already does this. If one fits, I use it and stop.
2. I name the artifact first, then the steps that need judgment. A step that only repeats the description is left out.
3. I put the inputs in a JSON file; `references/request.example.json` is a complete one.
4. I preview: `python3 scripts/scaffold.py --values request.json`
5. I create it: the same command with `--write --root DIR`. For a plugin, `DIR` is `plugins/NAME`. Without `--root` it goes to `.agents/skills/`.
6. I run the new skill once by hand and read the artifact before I call it finished.

## Validation

- [ ] The new skill's own `scripts/scaffold.py` produced its artifact.
- [ ] `check_skill.py` from `author-skills` printed PASS for it.
- [ ] Every step states a decision or an action.

## Common Pitfalls

| Pitfall | Solution |
|---------|----------|
| Changing the script to change the output | Change `assets/model.json` or the template; the script is shared. |
| Adding an input the template never uses | The check fails it. Remove it or use it. |
| Long detail in SKILL.md | Move it to `references/` and link to it. |

## References

- [Example request](./references/request.example.json)
- [The request that made create-plugin](./references/create-plugin.request.json)
- [Model and template format](./references/model-format.md)
- [Blueprint for a skill that builds a whole product](./references/modular-product-blueprint.md)
''')
j(f'{c}/references/request.example.json', {
    "name": "write-release-note", "description": "Write one release note from a finished change.",
    "use_when": "a change has shipped and users need to know what is different",
    "artifact": "release note", "folder": "release-notes",
    "step": ["Name the change a user would notice, not the code that changed.", "Say what the user has to do, or state that nothing is needed."],
    "check": ["The note names no internal file or class."], "section": ["What changed", "What to do"]})
j(f'{c}/references/create-plugin.request.json', {
    "name": "create-plugin", "description": "Create a new plugin folder that can be installed on its own.",
    "use_when": "a group of related skills needs its own plugin, or when asked to make, add or start a plugin; use create-skill for the skills inside it",
    "artifact": "plugin", "folder": "plugins", "file": "{{name}}/README.md",
    "step": ["Name the one subject the plugin covers. If an existing plugin already covers it, add a skill there and stop.",
             "Run the marketplace.py add operation of manage-marketplace. It runs this skill for the plugin, create-skill for its first skill, and then registers both in the model.",
             "Outside a marketplace, run this skill's own script with --root set to the project folder, then run create-skill with --root set to the new plugin folder."],
    "check": ["The plugin holds at least one skill that passes check_skill.py.", "marketplace.py check prints PASS and every host catalog lists the plugin."],
    "section": ["Skills"], "closing": "The skills are in [skills/](skills/). Each one runs by hand from its own scripts folder."})
w(f'{c}/references/model-format.md', '''# Model and template format

`assets/model.json` has five keys.

| Key | Meaning |
|-----|---------|
| `kind` | What the skill makes, in plain words. |
| `host` | Default host folder: `agents` means `.agents`, `claude` means `.claude`. |
| `scope` | `project` for the current folder, `global` for the home folder. |
| `inputs` | One entry per input. |
| `files` | Which template goes to which target. `"self": true` copies the script itself. |

An input can set:

| Setting | Effect |
|---------|--------|
| `help` | Text shown for the input. Always present. |
| `required`, `default`, `choices` | What they say. |
| `slug` | Lowercase and hyphenated only. Also creates `NAME_title`. |
| `quoted` | Escapes the value for use inside double quotes in JSON or YAML. |
| `list`, `item`, `join` | Can repeat; `item` is the text for each one, with `{{value}}` and `{{n}}`; `join` goes between them. |
| `wrap` | Text placed around the value; nothing appears when the input is empty. |

In a template, `{{name}}` becomes the value and `{{!name}}` becomes the literal text `{{name}}`. The second form is how a template can produce another template.
''')
w(f'{c}/references/modular-product-blueprint.md', rd(S / 'skill-creator/skills/create-skill/assets/templates/references/modular-product-blueprint.md.template'))
j(f'{c}/assets/model.json', model(dict(kind='skill', inputs={
    "name": {**N, "help": "name of the new skill"},
    "description": D("what the skill does, as a sentence", quoted=True),
    "use_when": D("requests that should trigger it", quoted=True),
    "artifact": D("what the skill leaves behind, e.g. 'release note'", quoted=True),
    "folder": {"help": "folder the artifact goes in", "required": True, "slug": True},
    "file": {"help": "path inside that folder; {{name}} stands for the artifact's name", "default": "{{name}}.md", "quoted": True},
    "step": D("one decision or action; repeat in order", list=True, item="{{n}}. {{value}}\n"),
    "check": D("one observable check; repeat for more", list=True, item="- [ ] {{value}}\n"),
    "section": {"help": "one heading in the artifact; repeat for more", "list": True, "default": ["Result"], "item": "## {{value}}\n", "join": "\n"},
    "closing": {"help": "fixed line under the last heading of every artifact", "wrap": "\n{{value}}\n"}},
    files=[{"template": "SKILL.md.template", "target": "skills/{{name}}/SKILL.md"},
           {"template": "model.json.template", "target": "skills/{{name}}/assets/model.json"},
           {"template": "artifact.md.template", "target": "skills/{{name}}/assets/templates/artifact.md.template"},
           {"self": True, "target": "skills/{{name}}/scripts/scaffold.py"}])))
w(f'{c}/assets/templates/SKILL.md.template', '''---
name: {{name}}
description: "{{description}} Use when {{use_when}}."
---

# {{name_title}}

{{description}}

## Workflow

{{step}}
## Generate the {{artifact}}

`python3 scripts/scaffold.py --describe` shows the inputs. I preview with `--name NAME --summary TEXT` and add `--write` to create `{{folder}}/{{file}}` in `.agents`, or in the folder given with `--root`.

## Validation

{{check}}''')
w(f'{c}/assets/templates/model.json.template', '''{
  "kind": "{{artifact}}",
  "host": "agents",
  "scope": "project",
  "inputs": {
    "name": {"help": "name of this {{artifact}}", "required": true, "slug": true},
    "summary": {"help": "one-sentence summary", "required": true}
  },
  "files": [
    {"template": "artifact.md.template", "target": "{{folder}}/{{file}}"}
  ]
}
''')
w(f'{c}/assets/templates/artifact.md.template', '# {{!name_title}}\n\n{{!summary}}\n\n{{section}}{{closing}}')
w('plugins/skills/README.md', r1(rd(S / 'skills/README.md'), '## Tips\n', '''## Skills

| Skill | Purpose |
|-------|---------|
| [create-skill](skills/create-skill/SKILL.md) | Makes a new skill. |
| [author-skills](skills/author-skills/SKILL.md) | Checks and improves one that exists. |

## Tips
'''))

# marketplace plugin
m = 'plugins/marketplace/skills/manage-marketplace'
for x in ('marketplace.py', 'check_skill.py'):
    w(f'{m}/scripts/{x}', (B / x).read_text())
w(f'{m}/assets/shared/scaffold.py', (B / 'scaffold.py').read_text())
for n, x in (('catalog-metadata', {"metadata": {"description": "{{description}}"}}),
             ('catalog-interface', {"interface": {"displayName": "{{display_name}}"}}), ('catalog-plain', {})):
    j(f'{m}/assets/templates/{n}.json.template', {"name": "{{name}}", "owner": {"name": "{{owner}}"}, **x, "plugins": "{{plugins}}"})
j(f'{m}/assets/templates/plugin.json.template', {"name": "{{name}}", "version": "{{version}}", "description": "{{description}}", "skills": ["./skills/"]})
w(f'{m}/assets/templates/README.md.template', '''# {{display_name}}

{{description}}

## Plugins

| Plugin | Skills | What it does |
|--------|--------|--------------|
{{plugin_table}}

## Host catalogs

| Host | Catalog |
|------|---------|
{{host_table}}

## Builders

These skills build the marketplace. Only the ones under `plugins/` are listed for users.

| Skill | Where |
|-------|-------|
{{builder_table}}

## Use it

One file, `marketplace.model.json`, describes this marketplace. The catalogs, plugin manifests, this README and `AGENTS.md` are rendered from it.

```bash
M={{manager}}/scripts/marketplace.py
python3 $M list     # what is here
python3 $M build    # render everything from the model
python3 $M check    # prove disk and model agree
```

A new plugin with its first skill, where `skill.json` holds the inputs of `create-skill`:

```bash
python3 $M add --plugin release-notes --description "Writes release notes." --values skill.json
```

A new marketplace from this one. `--plugins` is optional and copies existing plugins over:

```bash
python3 $M new --name github-agent-skills --owner "{{owner}}" \\
  --description "Skills for working with GitHub." --to ../github-agent-skills
```
''')
w(f'{m}/assets/templates/AGENTS.md.template', '''# {{display_name}}: instructions for agents

This marketplace lists {{plugin_count}} plugins under `plugins/`. `marketplace.model.json` is the only description of it.

## Read in this order

1. `marketplace.model.json`
2. The plugin's `README.md`
3. The skill's `SKILL.md`, then `references/`, then `assets/`, then `scripts/`

## Laws

1. I run functionality through a skill. When none exists, I run `create-skill` first.
2. Every skill has a script and assets, and runs by hand with Python 3 alone.
3. I change a model or a template, not a generated file. `build` overwrites catalogs, plugin manifests, `README.md`, this file and each `scripts/scaffold.py`.
4. A host is a value in the model, not a separate design.
5. Every marketplace carries the builders. It lists them for users only when they are its subject.
6. `check` must print PASS before I call a change finished.
''')
w(f'{m}/references/model-format.md', '''# marketplace.model.json

| Key | Meaning |
|-----|---------|
| `name`, `display_name`, `owner`, `description` | Identity of the marketplace. |
| `hosts` | One entry per host catalog. |
| `plugins` | `name`, `version` and `description` of each plugin. The folder is `plugins/NAME`. |

A host entry has:

| Key | Meaning |
|-----|---------|
| `name` | The host. |
| `catalog` | Where that host looks for the catalog. |
| `template` | Catalog shape: `catalog-metadata`, `catalog-interface` or `catalog-plain`, each ending in `.json.template`. |
| `manifest` | Optional. Path inside each plugin where the host looks for `plugin.json`. |

Adding a host is one more entry. A host with a new catalog shape also needs one template in `assets/templates/`.

I raise a plugin's `version` in the model whenever its content changes, because hosts use it to notice updates.
''')
w(f'{m}/SKILL.md', '''---
name: manage-marketplace
description: "List, build, check, extend or generate a plugin marketplace from its marketplace.model.json. Use when adding a plugin, changing a catalog or host, checking that a marketplace is consistent, or starting a new marketplace from this template; use create-skill for a single skill."
---

# Manage a marketplace

I render every catalog and manifest from one model, so no two copies can disagree.

## Inputs

| Operation | Needs | Does |
|-----------|-------|------|
| `list` | nothing | Shows plugins and their skills. |
| `build` | nothing | Writes every generated file. |
| `check` | nothing | Compares disk with the model and checks every skill. Writes nothing. |
| `add` | `--plugin --description --values` | Runs `create-plugin`, then `create-skill`, then registers both. |
| `new` | `--name --owner --description --to` | Generates another marketplace. `--plugins a,b` copies existing plugins over. |

## Workflow

1. I run `python3 scripts/marketplace.py check` first, so I know what was already wrong.
2. I change `marketplace.model.json`, a template or a skill. I never edit a generated file.
3. I raise the plugin's version in the model when its content changed.
4. I run `build`, then `check`, and report its output as it is.

`new` puts the builders in `.agents/skills`, so the new marketplace can grow without listing them for its users.

## Validation

- [ ] `check` prints PASS.
- [ ] A second `build` reports 0 changed.

## References

- [Model format](./references/model-format.md)
''')
w('plugins/marketplace/README.md', '''# marketplace/

> Creates plugins, and builds, checks and generates marketplaces from one model

| Skill | Purpose |
|-------|---------|
| [create-plugin](skills/create-plugin/SKILL.md) | Make a new plugin. Created by `create-skill`. |
| [manage-marketplace](skills/manage-marketplace/SKILL.md) | List, build, check, add a plugin, or start a new marketplace. |
''')
desc = lambda p: json.loads((S / p / 'plugin.json').read_text(encoding='utf-8'))['description']
P = [("marketplace", "0.1.0", "Create plugins, and build, check and generate marketplaces from one declared model."),
     ("skills", "0.2.0", "Create, check and improve skills: a creator that makes template-driven skills, and a reference for the skills/ directory.")]
P += [(p, "0.2.0", desc(p)) for p in ["agent-config", "rules", "commands", "agents", "workflows", "output-styles", "agent-memory", "projects", "themes"]]
meta = "catalog-metadata.json.template"
j('marketplace.model.json', {
    "name": "marketplace-template", "display_name": "Marketplace Template", "owner": "Tooensure",
    "description": "The default template-driven, declarative base that every marketplace is generated from.",
    "hosts": [
        {"name": "claude", "catalog": ".claude-plugin/marketplace.json", "template": meta, "manifest": ".claude-plugin/plugin.json"},
        {"name": "cursor", "catalog": ".cursor-plugin/marketplace.json", "template": meta},
        {"name": "codex", "catalog": ".agents/plugins/marketplace.json", "template": "catalog-interface.json.template", "manifest": ".codex-plugin/plugin.json"},
        {"name": "github", "catalog": ".github/plugin/marketplace.json", "template": "catalog-plain.json.template", "manifest": "plugin.json"}],
    "plugins": [dict(zip(("name", "version", "description"), p)) for p in P]})
shutil.copy(SRC / 'LICENSE', O / 'LICENSE')
w('.gitignore', '__pycache__/\n*.pyc\n')
w('PROVENANCE.md', '''# Provenance

- Extracted from `shawn2024bellazan-prog/agent-skills`, branch `feat/scaffold-scripts`, commit `d5788ff`.
- That repository began as a file copy of https://github.com/dotnet/skills at `95e7d0cb7994d47b5789baa68e13f7a2f348b956` (MIT). Its plugin packaging convention is reused here; none of its .NET skills or tests are.
''')
w(f'{c}/scripts/scaffold.py', (B / 'scaffold.py').read_text())
# the plugin creator is made by the skill creator, not written by hand
sys.exit(subprocess.run([sys.executable, str(O / c / 'scripts/scaffold.py'), '--values', str(O / c / 'references/create-plugin.request.json'),
                         '--root', str(O / 'plugins/marketplace'), '--write']).returncode)
