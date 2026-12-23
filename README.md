# Bawwab Eval — LLM Evaluation Harness for Arabic Regulatory Compliance

Evaluation harness for an Arabic Saudi regulatory-compliance LLM advisor — deterministic checks, LLM-as-judge, and hallucination detection with CI-gateable reports.

This repository documents the evaluation approach behind [Bawwab](https://bawwab.netlify.app), an Arabic RTL platform for Saudi Labor Law, PDPL, and ZATCA e-invoicing compliance.

## Why evaluation matters here

Regulatory advice is high-stakes: a fluent but wrong answer can create legal or financial exposure. Bawwab therefore treats model reliability as a measurable engineering discipline, not a prompt-writing exercise. Compliance logic that can be deterministic is tested deterministically; LLM output is tested against structured rules and curated cases before release.

## What the harness checks

- **Deterministic rule checks** — compliance calculations, violation detection, exposure estimates, and deadline logic against structured expected outcomes.
- **LLM-as-judge scoring** — answer quality, relevance, and grounding for Arabic regulatory questions.
- **Hallucination detection** — unsupported claims, invented articles, and answers that go beyond the retrieved/structured source material.
- **Regression suites** — curated cases across Saudi Labor Law, PDPL, and ZATCA e-invoicing, rerun when prompts, models, or rules change.
- **CI-gateable reports** — pass/fail summaries designed to block a release when reliability drops.

## Evaluation flow

```mermaid
flowchart LR
    CASES[Curated Arabic compliance cases] --> RUN[Advisor + rules engine]
    RUN --> DET[Deterministic checks]
    RUN --> JUDGE[LLM-as-judge]
    RUN --> HALL[Hallucination detection]
    DET --> REPORT[CI-gateable report]
    JUDGE --> REPORT
    HALL --> REPORT
```

## My role

Designed and engineered the Python evaluation harness as part of building Bawwab end to end — product, interface, backend, AI advisor, and reliability testing.

## Stack

Python · Anthropic Claude API · Structured compliance rules · LLM-as-judge · Regression testing

## Related repositories

- [bawwab](https://github.com/9sultan9/bawwab) — the live regulatory intelligence platform.
- [9sultan9](https://github.com/9sultan9/9sultan9) — profile and featured work.

---

Built by [Sultan Al-Dawsari](https://github.com/9sultan9), AI Forward Deployed Engineer.
