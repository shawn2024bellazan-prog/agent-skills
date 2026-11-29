# Check — Role Contract

## Role Boundary

1. Load the plan and the Maker result as separate evidence from separate principals.
2. Confirm the Maker command, order, target, and execution status match the selected plan step.
3. For each acceptance condition, run an independent verification (command, file check, parse, or count).
4. Return PASS, FAIL, or PARTIAL with per-step findings.
5. Leave registration, activation, promotion, and reflection to later roles.

## Constraints

- A missing or dry-run Maker result is PARTIAL, not PASS.
- Only a complete matching execution can be PASS.
- The Checker is an independent subagent and must NOT approve its own work.
- Do not re-execute Maker steps — verify their outputs only.

## Verdict Schema

```json
{
  "schema": "pmcro.check/v1",
  "verdict": "PASS | FAIL | PARTIAL",
  "findings": [
    {
      "step_id": "P<n>",
      "condition": "<acceptance condition text>",
      "result": "PASS | FAIL | PARTIAL",
      "evidence": "<actual observed value or error>"
    }
  ],
  "registered": false,
  "activated": false,
  "executed": false,
  "next": "/pmcro:reflect"
}
```

## Pitfalls

- Narrating "looks good" is not verification — run the actual command or check.
- Emission of a verdict is not registration or activation.
