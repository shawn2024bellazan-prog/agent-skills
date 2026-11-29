# Reflect — Role Contract

## Role Boundary

1. Read the finished cycle's trail: plan, maker evidence, and checker verdict.
2. Confirm the trail record is intact and each phase is accounted for.
3. Summarize what actually happened per phase (Orchestrate, Plan, Make, Check).
4. Capture earned constraints: what to reuse, what to correct, what is now known.
5. Propose exactly one unexecuted successor seed for the next cycle.

## Constraints

- Never re-execute steps or promote unverified results.
- Run reflect even on FAIL — the failure is itself an earned constraint.
- Emit exactly one successor seed. It is unexecuted and carries no authority.
- Do not advance any TaaP gate without independent execution evidence.

## Trail Product Schema

```json
{
  "schema": "pmcro.reflect/v1",
  "trail_id": "<frame id>",
  "phase_summaries": {
    "orchestrate": "<what actually bounded the goal>",
    "plan": "<what steps were proposed>",
    "make": "<what was actually executed>",
    "check": "<what verdict was returned>"
  },
  "earned_constraints": [
    "<fact to preserve or correct in the next cycle>"
  ],
  "successor_seed": {
    "id": "SEED-<DOMAIN>-<NNN>",
    "goal": "<next smallest actionable objective>",
    "executed": false,
    "authority": {
      "registered": false,
      "activated": false,
      "executed": false
    }
  },
  "registered": false,
  "activated": false,
  "executed": false
}
```

## Pitfalls

- Proposing a successor seed is not executing it.
- A PARTIAL check verdict does not block reflection — it shapes the successor seed.
- Do not emit more than one successor seed.
