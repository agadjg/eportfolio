"""Offline tests: model name (OPENAI_MODEL, else gpt-6-luna) and reasoning effort
(OPENAI_REASONING_EFFORT, else "none"; "off" sends nothing) come from one place."""
import json

from types import SimpleNamespace

import pytest

from agent import assessment_judge, baseline, input_parser, planner, screening_judge
from agent.model_setting import (DEFAULT_MODEL, DEFAULT_REASONING_EFFORT, chat_reasoning_options, model_name,
                                 reasoning_options)
from tests.test_assessment_postloop import PAPERS as ASSESSED_PAPERS, PLAN
from tests.test_baseline import services  # noqa: F401  (pytest fixture with a mocked synthesis client)
from tests.test_screening_judge import PAPERS as SCREENED_PAPERS, RQ, SUBQUESTIONS


class StopCall(Exception):
    """Raised by the fake client after recording the request, so no response is needed."""


def use_model(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("OPENAI_MODEL", raising=False)
    else:
        monkeypatch.setenv("OPENAI_MODEL", value)


def use_effort(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("OPENAI_REASONING_EFFORT", raising=False)
    else:
        monkeypatch.setenv("OPENAI_REASONING_EFFORT", value)


@pytest.mark.parametrize("value, expected", [
    (None, "gpt-6-luna"),
    ("", "gpt-6-luna"),
    ("   ", "gpt-6-luna"),
    ("gpt-4o-mini", "gpt-4o-mini"),
])
def test_model_name_default_and_override(monkeypatch, value, expected):
    use_model(monkeypatch, value)
    assert DEFAULT_MODEL == "gpt-6-luna"
    assert model_name() == expected


# (env value, effort expected in the request); None means no reasoning parameter is sent.
EFFORT_CASES = [(None, "none"), ("low", "low"), ("off", None)]


@pytest.mark.parametrize("value, expected", [
    (None, "none"),
    ("", "none"),
    ("   ", "none"),
    ("low", "low"),
    ("off", None),
    (" OFF ", None),
])
def test_reasoning_options_default_override_and_off(monkeypatch, value, expected):
    use_effort(monkeypatch, value)
    assert DEFAULT_REASONING_EFFORT == "none"
    assert reasoning_options() == ({"reasoning": {"effort": expected}} if expected else {})
    assert chat_reasoning_options() == ({"reasoning_effort": expected} if expected else {})


@pytest.mark.parametrize("model, expected_model", [(None, "gpt-6-luna"), ("test-model", "test-model")])
@pytest.mark.parametrize("value, effort", EFFORT_CASES)
def test_adaptive_stages_send_configured_model_and_effort(monkeypatch, model, expected_model, value, effort):
    use_model(monkeypatch, model)
    use_effort(monkeypatch, value)
    sent = {}

    def recorder(stage):
        def parse(**kwargs):
            sent[stage] = kwargs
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
    assert set(sent) == {"input_parser", "planner", "screening", "assessment"}
    for stage, kwargs in sent.items():
        assert kwargs["model"] == expected_model
        assert kwargs["temperature"] == 0
        # The input parser uses Chat Completions (top-level reasoning_effort); the rest use Responses.
        sent_effort = (kwargs.get("reasoning_effort") if stage == "input_parser"
                       else kwargs.get("reasoning", {}).get("effort"))
        assert sent_effort == effort
        assert ("reasoning" in kwargs) == (effort is not None and stage != "input_parser")
        assert ("reasoning_effort" in kwargs) == (effort is not None and stage == "input_parser")


@pytest.mark.parametrize("value, options, expected", [
    (None, [], "gpt-6-luna"),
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


@pytest.mark.parametrize("value, effort", EFFORT_CASES)
def test_baseline_synthesis_sends_and_records_effort(monkeypatch, tmp_path, services, value, effort):
    use_model(monkeypatch, None)
    use_effort(monkeypatch, value)
    _, _, client = services
    destination = tmp_path / "baseline"
    state = baseline.run_baseline("Sleep question?", destination, config=baseline.BaselineConfig(max_selected=1))
    assert state["execution"]["status"] == "completed"
    sent = client.responses.parse.call_args.kwargs
    recorded = json.loads((destination / "synthesis_request.json").read_text())
    assert sent["model"] == "gpt-6-luna"
    assert sent["temperature"] == 0 and recorded["temperature"] == 0
    if effort is None:
        assert "reasoning" not in sent and "reasoning" not in recorded
    else:
        assert sent["reasoning"] == recorded["reasoning"] == {"effort": effort}
