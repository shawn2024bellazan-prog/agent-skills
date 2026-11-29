# pmcro plugin

Five independent PMCR-O role skills for the Plan-Make-Check-Reflect-Orchestrate cycle.

## Skills

| Skill | Command | Purpose |
|-------|---------|---------|
| orchestrate | `/pmcro:orchestrate` | Own a high-level goal; bound and delegate to planner |
| plan | `/pmcro:plan` | Derive the minimum executable plan from validated resources |
| make | `/pmcro:make` | Execute one authorized plan step; retain raw evidence |
| check | `/pmcro:check` | Independently verify maker output against the plan |
| reflect | `/pmcro:reflect` | Record evidence; emit exactly one unexecuted successor seed |

## Usage

```text
/pmcro:orchestrate "<goal>"
/pmcro:plan "<bounded objective>"
/pmcro:make "<authorized step>"
/pmcro:check "<maker evidence>"
/pmcro:reflect "<checked trail>"
```

## Progressive Disclosure

Each skill loads only the references it needs. Run `scripts/validate.py` from any skill folder to verify structural compliance.

## Install

```text
/plugin install pmcro
```
