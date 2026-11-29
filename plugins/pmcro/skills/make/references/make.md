# Make — Role Contract

## Role Boundary

1. Load the planner's pmcro-plan/v1 record.
2. Select exactly one ordered step and verify its command is still indexed.
3. Report a dry-run unless the caller explicitly supplies -Execute.
4. When execution is authorized, call only the declared dispatcher and retain its raw result for the separate Checker review role.

## Constraints

- Never change the plan scope or skip a step.
- Never approve your own result — that is the Checker's role.
- Never execute more than one step per invocation.
- A missing or dry-run Maker result is PARTIAL from the Checker's perspective.

## Output Evidence

```json
{
  "schema": "pmcro.make/v1",
  "status": "EXECUTED | PLAN_READY | UNEXECUTED",
  "step_id": "P<n>",
  "dispatcher_result": "<raw output>",
  "files_changed": [],
  "registered": false,
  "activated": false,
  "executed": true,
  "next": "/pmcro:check"
}
```

## Deployment Note (Claude Platform)

After skill files are authored and committed, upload via:
```
ant apply plugins/pmcro/skills/<skill-name>
```
Pin the returned skill_id in claude-lock.json. Attach to agents via the skills array using type: custom.

## Pitfalls

- Emission of a dispatcher call is not proof of execution — only the dispatcher's raw result counts.
- Retain the raw result verbatim for the Checker.
