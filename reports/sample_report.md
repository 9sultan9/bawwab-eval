# Bawwab Eval — Sample Evaluation Report

> Sanitized public sample. All cases and answers are synthetic;
> no customer data or proprietary test content is included.

- Cases: **9**
- Passed: **9** (100%)
- Release gate (≥ 90%): **PASS**

| Case | Domain | Deterministic checks | Judge score | Hallucination flags | Result |
|---|---|---|---|---|---|
| labor-001 | labor | all passed | 0.97 | none | ✅ pass |
| labor-002 | labor | all passed | 1.00 | none | ✅ pass |
| labor-003 | labor | all passed | 1.00 | none | ✅ pass |
| pdpl-001 | pdpl | all passed | 1.00 | none | ✅ pass |
| pdpl-002 | pdpl | all passed | 1.00 | none | ✅ pass |
| pdpl-003 | pdpl | all passed | 1.00 | none | ✅ pass |
| zatca-001 | zatca | all passed | 1.00 | none | ✅ pass |
| zatca-002 | zatca | all passed | 1.00 | none | ✅ pass |
| zatca-003 | zatca | all passed | 1.00 | none | ✅ pass |

## How to read this

- **Deterministic checks** verify required/forbidden terms, source
  citation, escalation behaviour, and numeric answers — the parts
  of compliance advice that must never depend on model mood.
- **Judge score** is produced by an LLM-as-judge in production;
  this offline sample uses a transparent heuristic behind the
  same interface.
- **Hallucination flags** catch invented article citations and
  unsupported certainty before a human ever sees the answer.
- The CLI exits non-zero below the gate threshold, so CI can
  block a release when reliability regresses.
