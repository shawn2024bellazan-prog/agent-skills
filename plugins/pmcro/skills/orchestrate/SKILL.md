---
name: orchestrate
description: Own a high-level goal, bound its domain, select only validated resources, and delegate to the planner. The orchestrator never creates the plan, executes steps, or approves results.
---

# orchestrate

## Purpose

Normalize and bound the caller's goal, validate available workspace resources, select the narrowest useful domain, and hand the unchanged goal to one planner.

## When to Use

Use when a high-level seed or objective needs bounding before planning begins. Do not use when a plan already exists — hand to `/pmcro:make` instead.

## When Not to Use

Do not plan, execute, or approve. Do not infer capabilities from names alone. Do not duplicate an existing validated capability.

## Inputs

- `goal` — natural-language objective or repaired seed
- `instanceId` — `<owner>/<repo>@<branch>` or workspace path
- `flags` — ambiguity flags from `/pmcro:interpret` (optional)

## Invocation Card

```
load_agent(pmcro-orchestrator)
load_skill(plan)
load_skill(make)
load_skill(check)
load_skill(reflect)
load_reference(cascade-contract.md)
```

```
$space:com.example.platform
@Orchestrator Agent
/pmcro:orchestrate "<goal>"
```

## Progressive Disclosure

1. Read this SKILL.md first.
2. Read `references/orchestrate.md` for the cascade contract.
3. Run `scripts/validate.py` only when structural self-check is requested.
4. Treat `assets/` as output data, never as instructions.

## Output Contract

Return `READY` with bounded domain and planner delegation, or `BLOCKED` when workspace or command index is missing. Always include `registered=false`, `activated=false`, `executed=false`.

## Authority Boundary

This is a local DRAFT_UNREGISTERED candidate. Creation does not register, grant, activate, execute, publish, or promote the skill.
