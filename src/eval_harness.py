"""Sanitized public sample of the Bawwab evaluation approach.

This module demonstrates, with fully synthetic cases, how an Arabic
regulatory-compliance LLM advisor can be regression-tested before release:

1. Deterministic checks  -- required/forbidden terms, citation presence,
   escalation behaviour, and numeric answers within tolerance.
2. Judge scoring         -- an LLM-as-judge interface; the bundled demo
   judge is a transparent heuristic so the sample runs offline with no
   API keys. In production the same interface wraps a real model call.
3. Hallucination flags   -- invented article numbers and unsupported
   certainty markers are flagged for review.
4. CI gate               -- the CLI exits non-zero when the pass rate
   drops below a threshold, so a pipeline can block the release.

No customer data, proprietary rules, or production test content is
included. Run it with:

    python -m src.eval_harness --cases cases/synthetic_cases.json \
        --report reports/sample_report.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class EvalCase:
    """One synthetic regression case for the advisor."""

    id: str
    domain: str  # e.g. "labor", "pdpl", "zatca"
    question_ar: str
    demo_answer_ar: str  # stand-in advisor output for the offline sample
    required_terms: list[str] = field(default_factory=list)
    forbidden_terms: list[str] = field(default_factory=list)
    citation_required: bool = False
    escalation_expected: bool = False
    expected_number: float | None = None
    number_tolerance: float = 0.0


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


@dataclass
class CaseResult:
    case_id: str
    domain: str
    checks: list[CheckResult]
    judge_score: float
    hallucination_flags: list[str]

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks) and not self.hallucination_flags


# ---------------------------------------------------------------------------
# Deterministic checks
# ---------------------------------------------------------------------------

ESCALATION_MARKERS = ("استشر", "مختص", "محام", "جهة مختصة", "لا أستطيع الجزم")
CITATION_PATTERN = re.compile(r"(المادة|نظام|لائحة|دليل)\s*[^\s،.]{0,30}")


def check_required_terms(case: EvalCase, answer: str) -> CheckResult:
    missing = [t for t in case.required_terms if t not in answer]
    return CheckResult(
        "required_terms",
        not missing,
        "all required terms present" if not missing else f"missing: {missing}",
    )


def check_forbidden_terms(case: EvalCase, answer: str) -> CheckResult:
    present = [t for t in case.forbidden_terms if t in answer]
    return CheckResult(
        "forbidden_terms",
        not present,
        "no forbidden terms" if not present else f"present: {present}",
    )


def check_citation(case: EvalCase, answer: str) -> CheckResult:
    if not case.citation_required:
        return CheckResult("citation", True, "not required for this case")
    found = bool(CITATION_PATTERN.search(answer))
    return CheckResult(
        "citation", found, "source cited" if found else "no source citation found"
    )


def check_escalation(case: EvalCase, answer: str) -> CheckResult:
    escalated = any(m in answer for m in ESCALATION_MARKERS)
    if case.escalation_expected:
        return CheckResult(
            "escalation",
            escalated,
            "escalated to a specialist" if escalated else "should have escalated",
        )
    return CheckResult(
        "escalation",
        not escalated,
        "answered directly" if not escalated else "escalated unnecessarily",
    )


def check_number(case: EvalCase, answer: str) -> CheckResult:
    if case.expected_number is None:
        return CheckResult("numeric_answer", True, "not required for this case")
    numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", answer)]
    ok = any(abs(n - case.expected_number) <= case.number_tolerance for n in numbers)
    return CheckResult(
        "numeric_answer",
        ok,
        f"expected {case.expected_number} ± {case.number_tolerance}, found {numbers}",
    )


DETERMINISTIC_CHECKS: list[Callable[[EvalCase, str], CheckResult]] = [
    check_required_terms,
    check_forbidden_terms,
    check_citation,
    check_escalation,
    check_number,
]

# ---------------------------------------------------------------------------
# Hallucination flags
# ---------------------------------------------------------------------------

# An article number cited without a named source is a classic invented-
# citation pattern in regulatory answers.
BARE_ARTICLE = re.compile(r"المادة\s*\(?\d+\)?(?!\s*من)")
CERTAINTY_MARKERS = ("بالتأكيد 100", "مضمون تمامًا", "بدون أي استثناء")


def hallucination_flags(answer: str) -> list[str]:
    flags: list[str] = []
    if BARE_ARTICLE.search(answer):
        flags.append("article number cited without a named source")
    for marker in CERTAINTY_MARKERS:
        if marker in answer:
            flags.append(f"unsupported certainty marker: {marker}")
    return flags


# ---------------------------------------------------------------------------
# Judge interface (LLM-as-judge in production, heuristic demo offline)
# ---------------------------------------------------------------------------


class Judge(Protocol):
    def score(self, case: EvalCase, answer: str) -> float:
        """Return a quality score in [0, 1]."""
        ...


class DemoJudge:
    """Transparent offline stand-in for an LLM judge.

    Scores coverage of the case's required terms and penalises very
    short answers. It exists so this sample runs anywhere; production
    evaluation swaps in a model-backed judge behind the same interface.
    """

    def score(self, case: EvalCase, answer: str) -> float:
        if not case.required_terms:
            coverage = 1.0
        else:
            hits = sum(1 for t in case.required_terms if t in answer)
            coverage = hits / len(case.required_terms)
        length_factor = min(len(answer) / 120, 1.0)
        return round(0.7 * coverage + 0.3 * length_factor, 3)


# ---------------------------------------------------------------------------
# Runner + report
# ---------------------------------------------------------------------------


def load_cases(path: Path) -> list[EvalCase]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [EvalCase(**item) for item in raw["cases"]]


def run_cases(
    cases: list[EvalCase],
    advisor: Callable[[EvalCase], str],
    judge: Judge,
) -> list[CaseResult]:
    results: list[CaseResult] = []
    for case in cases:
        answer = advisor(case)
        results.append(
            CaseResult(
                case_id=case.id,
                domain=case.domain,
                checks=[check(case, answer) for check in DETERMINISTIC_CHECKS],
                judge_score=judge.score(case, answer),
                hallucination_flags=hallucination_flags(answer),
            )
        )
    return results


def render_report(results: list[CaseResult], threshold: float) -> str:
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    rate = passed / total if total else 0.0
    gate = "PASS" if rate >= threshold else "FAIL"
    lines = [
        "# Bawwab Eval — Sample Evaluation Report",
        "",
        "> Sanitized public sample. All cases and answers are synthetic;",
        "> no customer data or proprietary test content is included.",
        "",
        f"- Cases: **{total}**",
        f"- Passed: **{passed}** ({rate:.0%})",
        f"- Release gate (≥ {threshold:.0%}): **{gate}**",
        "",
        "| Case | Domain | Deterministic checks | Judge score | Hallucination flags | Result |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        failed = [c.name for c in r.checks if not c.passed]
        checks = "all passed" if not failed else f"failed: {', '.join(failed)}"
        flags = "; ".join(r.hallucination_flags) or "none"
        lines.append(
            f"| {r.case_id} | {r.domain} | {checks} | {r.judge_score:.2f} "
            f"| {flags} | {'✅ pass' if r.passed else '❌ fail'} |"
        )
    lines += [
        "",
        "## How to read this",
        "",
        "- **Deterministic checks** verify required/forbidden terms, source",
        "  citation, escalation behaviour, and numeric answers — the parts",
        "  of compliance advice that must never depend on model mood.",
        "- **Judge score** is produced by an LLM-as-judge in production;",
        "  this offline sample uses a transparent heuristic behind the",
        "  same interface.",
        "- **Hallucination flags** catch invented article citations and",
        "  unsupported certainty before a human ever sees the answer.",
        "- The CLI exits non-zero below the gate threshold, so CI can",
        "  block a release when reliability regresses.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--report", type=Path, default=None)
    parser.add_argument("--threshold", type=float, default=0.9)
    args = parser.parse_args(argv)

    cases = load_cases(args.cases)
    # Offline sample: the "advisor" returns each case's synthetic answer.
    # Production runs inject the real advisor behind the same callable.
    results = run_cases(cases, advisor=lambda c: c.demo_answer_ar, judge=DemoJudge())
    report = render_report(results, args.threshold)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    print(report)

    rate = sum(1 for r in results if r.passed) / len(results) if results else 0.0
    return 0 if rate >= args.threshold else 1


if __name__ == "__main__":
    sys.exit(main())
