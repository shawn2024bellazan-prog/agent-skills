# Plan — Role Contract

## Role Boundary

1. Receive one normalized goal and the orchestrator's bounded domain.
2. Validate the command index, each candidate entry, and its referenced file or directory before considering it. Ignore invalid or missing entries; report them as evidence.
3. Read only the validated skill descriptions or command contracts needed to assess fit.
4. Select the smallest ordered set of steps that fully covers the bounded goal. Prefer one step when sufficient.
5. State each step's target, evidence path, and acceptance condition.
6. Hand each proposed step to the explicit dispatcher. A separate Checker must review results before reflection or promotion.

## Step Schema

```json
{
  "id": "P<n>",
  "action": "<imperative description>",
  "targets": ["<file or resource path>"],
  "evidence": "<validated source or reference>",
  "acceptance": "<measurable pass condition>"
}
```

## Constraints

- An executable step is a proposal until the caller supplies -Execute to the dispatcher.
- A plan may include skill-only steps, but those remain model work and are never treated as executed scripts.
- If no valid capability remains, return PARTIAL or BLOCKED.

## Output Evidence

```json
{
  "schema": "pmcro-plan/v1",
  "status": "PLAN_READY | PARTIAL | BLOCKED",
  "steps": [],
  "acceptance_conditions": [],
  "registered": false,
  "activated": false,
  "executed": false,
  "next": "/pmcro:make"
}
```

## Pitfalls

- Proposing a step is not executing it.
- Do not add speculative or redundant steps.
- Do not approve Maker results.
