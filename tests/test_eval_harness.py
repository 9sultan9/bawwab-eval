"""Tests for the sanitized Bawwab Eval sample harness."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.eval_harness import (
    DemoJudge,
    EvalCase,
    hallucination_flags,
    load_cases,
    run_cases,
)

CASES_PATH = Path(__file__).resolve().parents[1] / "cases" / "synthetic_cases.json"


def test_synthetic_suite_passes_the_gate():
    cases = load_cases(CASES_PATH)
    assert len(cases) == 9
    results = run_cases(cases, advisor=lambda c: c.demo_answer_ar, judge=DemoJudge())
    assert all(r.passed for r in results)


def test_invented_article_citation_is_flagged():
    answer = "الحكم واضح في المادة 999 ويجب تطبيقه فورًا على جميع المنشآت."
    assert hallucination_flags(answer)


def test_missing_escalation_fails():
    case = EvalCase(
        id="x-001",
        domain="labor",
        question_ar="سؤال حساس",
        demo_answer_ar="تصرّف مباشرة دون مراجعة أحد، فالأمر بسيط وواضح تمامًا للجميع.",
        escalation_expected=True,
    )
    [result] = run_cases([case], advisor=lambda c: c.demo_answer_ar, judge=DemoJudge())
    assert not result.passed


def test_wrong_number_fails():
    case = EvalCase(
        id="x-002",
        domain="zatca",
        question_ar="كم النسبة؟",
        demo_answer_ar="النسبة هي 5% فقط بحسب ما أعرف من السوق المحلي حاليًا.",
        expected_number=15,
    )
    [result] = run_cases([case], advisor=lambda c: c.demo_answer_ar, judge=DemoJudge())
    assert not result.passed
