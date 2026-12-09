"""Offline tests: the model name comes from one setting (OPENAI_MODEL, else the code default)."""
from types import SimpleNamespace

import pytest

from agent import assessment_judge, baseline, input_parser, planner, screening_judge
from agent.model_setting import DEFAULT_MODEL, model_name
from tests.test_assessment_postloop import PAPERS as ASSESSED_PAPERS, PLAN
from tests.test_screening_judge import PAPERS as SCREENED_PAPERS, RQ, SUBQUESTIONS


class StopCall(Exception):
    """Raised by the fake client after recording the request, so no response is needed."""


def use_model(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("OPENAI_MODEL", raising=False)
    else:
        monkeypatch.setenv("OPENAI_MODEL", value)


@pytest.mark.parametrize("value, expected", [
    (None, "gpt-4o-mini"),
    ("", "gpt-4o-mini"),
    ("   ", "gpt-4o-mini"),
    ("test-model", "test-model"),
])
def test_model_name_default_and_override(monkeypatch, value, expected):
    use_model(monkeypatch, value)
    assert DEFAULT_MODEL == "gpt-4o-mini"
    assert model_name() == expected


def test_adaptive_stages_send_configured_model(monkeypatch):
    use_model(monkeypatch, "test-model")
    sent = {}

    def recorder(stage):
        def parse(**kwargs):
            sent[stage] = kwargs["model"]
            raise StopCall
        return parse

    monkeypatch.setattr(input_parser, "OpenAI", lambda **kwargs: SimpleNamespace(
        beta=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(parse=recorder("input_parser"))))))
    for name, module in (("planner", planner), ("screening", screening_judge), ("assessment", assessment_judge)):
        monkeypatch.setattr(module, "client", SimpleNamespace(responses=SimpleNamespace(parse=recorder(name))))

    calls = [
        lambda: input_parser.parse_research_input("How do agents support literature review?"),
        lambda: planner.plan_research(planner.PlannerRequest(original_rq=RQ, mode="initial")),
        lambda: screening_judge.evaluate_screening_batch(RQ, SUBQUESTIONS, SCREENED_PAPERS),
        lambda: assessment_judge.evaluate_assessment(PLAN, ASSESSED_PAPERS, {"subq1": ["W1"]}, {"subq1": 1},
                                                     "operational_limit_reached"),
    ]
    for call in calls:
        with pytest.raises(StopCall):
            call()
    assert sent == dict.fromkeys(("input_parser", "planner", "screening", "assessment"), "test-model")


@pytest.mark.parametrize("value, options, expected", [
    (None, [], "gpt-4o-mini"),
    ("test-model", [], "test-model"),
    ("test-model", ["--model", "explicit-model"], "explicit-model"),
])
def test_baseline_config_and_cli_follow_setting(monkeypatch, tmp_path, value, options, expected):
    use_model(monkeypatch, value)
    assert baseline.BaselineConfig().model == (value or DEFAULT_MODEL)
    captured = {}

    def fake_run(question, destination, *, queries=None, config=None):
        captured["model"] = config.model
        return {"execution": {"status": "completed"}, "verification": {"mechanical_checks_passed": True}}

    monkeypatch.setattr(baseline, "run_baseline", fake_run)
    assert baseline.main(["--question", "Q", "--output-dir", str(tmp_path / "run"), *options]) == 0
    assert captured["model"] == expected
