"""New state fields: defaults, save/reload round trip, and old saved states."""
import json

import pytest

from agent.baseline import BaselineConfig, estimate_cost
from agent.shared_state import ResearchState

NEW_EXECUTION_DEFAULTS = {
    "input_tokens": 0,
    "output_tokens": 0,
    "retrieval_calls": 0,
    "usage_complete": True,
    "call_log": [],
    "estimated_cost": None,
}
NEW_TOP_LEVEL_DEFAULTS = {
    "planner_prompt_version": None,
    "revision_log": [],
    "doi_check": None,
}


def _save_and_reload(state):
    """Mirror main.py: validate, dump to JSON, then load the JSON back."""
    text = ResearchState.model_validate(state).model_dump_json(indent=2)
    return ResearchState.model_validate(json.loads(text)).model_dump()


@pytest.mark.parametrize("name, default", NEW_TOP_LEVEL_DEFAULTS.items())
def test_new_top_level_field_default(name, default):
    assert ResearchState().model_dump()[name] == default


@pytest.mark.parametrize("name, default", NEW_EXECUTION_DEFAULTS.items())
def test_new_execution_field_default(name, default):
    assert ResearchState().model_dump()["execution"][name] == default


def test_default_status_unchanged():
    assert ResearchState().execution.status == "not_started"


def test_populated_fields_survive_save_and_reload():
    state = ResearchState().model_dump()
    state["planner_prompt_version"] = "abc123"
    state["revision_log"] = [{
        "iteration": 1,
        "target_subquestion_ids": ["subq2"],
        "gaps": {"subq2": ["no workplace samples"]},
        "old_queries": {"subq2": ["circadian rhythm performance"]},
        "new_queries": [{"query": "shift work chronotype productivity", "subquestion_ids": ["subq2"]}],
        "planner_queries": [{"query": "shift work chronotype productivity", "subquestion_ids": ["subq2"]}],
        "reason": "Target occupational settings missing from earlier results.",
    }]
    state["doi_check"] = {"total_checked": 5, "found": 3, "not_found": 1, "errors": 1,
                          "without_doi": 2, "results": [{"doi": "10.1000/a", "status": "found"}]}
    state["execution"].update(
        input_tokens=1200,
        output_tokens=300,
        retrieval_calls=4,
        usage_complete=False,
        call_log=[
            {"stage": "planner_initial", "model": "gpt-4o-mini", "input_tokens": 800, "output_tokens": 200},
            {"stage": "openalex", "model": None, "input_tokens": None, "output_tokens": None},
        ],
        estimated_cost={"currency": "USD", "kind": "estimate_from_user_supplied_rates",
                        "llm": 0.0005, "retrieval": None, "total": None},
    )
    assert _save_and_reload(state) == state


@pytest.mark.parametrize("status", [
    "operational_limit_reached", "iteration_limit_reached", "budget_exhausted",
])
def test_stop_statuses_accepted(status):
    state = ResearchState().model_dump()
    state["execution"]["status"] = status
    assert _save_and_reload(state)["execution"]["status"] == status


def test_old_saved_state_without_new_fields_still_loads():
    old = ResearchState().model_dump()
    for name in NEW_TOP_LEVEL_DEFAULTS:
        del old[name]
    for name in NEW_EXECUTION_DEFAULTS:
        del old["execution"][name]
    old["execution"]["status"] = "operational_limit_reached"
    loaded = ResearchState.model_validate(json.loads(json.dumps(old))).model_dump()
    for name, default in NEW_TOP_LEVEL_DEFAULTS.items():
        assert loaded[name] == default
    for name, default in NEW_EXECUTION_DEFAULTS.items():
        assert loaded["execution"][name] == default
    assert loaded["execution"]["status"] == "operational_limit_reached"


def test_old_revision_entry_without_planner_queries_still_loads():
    old = ResearchState().model_dump()
    old["revision_log"] = [{
        "iteration": 1,
        "target_subquestion_ids": ["subq2"],
        "gaps": {},
        "old_queries": {"subq2": ["initial query"]},
        "new_queries": [{"query": "new query", "subquestion_ids": ["subq2"]}],
        "reason": "Saved before planner_queries existed.",
    }]
    loaded = ResearchState.model_validate(json.loads(json.dumps(old))).model_dump()
    assert loaded["revision_log"][0]["planner_queries"] == []
    assert loaded["revision_log"][0]["new_queries"] == old["revision_log"][0]["new_queries"]


def test_default_execution_has_keys_read_by_estimate_cost():
    execution = ResearchState().model_dump()["execution"]
    cost = estimate_cost(execution, BaselineConfig())
    assert cost["llm"] == 0.0 and cost["total"] is None


def test_old_saved_state_without_call_log_still_loads():
    old = ResearchState().model_dump()
    for name in ("call_log", "input_tokens", "output_tokens", "retrieval_calls",
                 "usage_complete", "estimated_cost"):
        del old["execution"][name]
    loaded = ResearchState.model_validate(json.loads(json.dumps(old))).model_dump()
    assert loaded["execution"]["call_log"] == []
    assert loaded["execution"]["estimated_cost"] is None
