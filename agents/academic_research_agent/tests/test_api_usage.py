"""Offline tests for the central usage recorder (agent/api_usage.py)."""
from types import SimpleNamespace

from agent.api_usage import APIUsageTracker, UsageLimits
from agent.shared_state import ResearchState


def tracker():
    execution = ResearchState().model_dump()["execution"]
    return APIUsageTracker(execution, UsageLimits()), execution


def test_response_usage_split_and_logged_with_stage_and_model():
    usage_tracker, execution = tracker()
    usage = SimpleNamespace(input_tokens=30, output_tokens=12, total_tokens=42)
    usage_tracker.record_openai_response(SimpleNamespace(model="model-x", usage=usage), "screening")
    assert (execution["api_calls"], execution["tokens_used"]) == (1, 42)
    assert (execution["input_tokens"], execution["output_tokens"]) == (30, 12)
    assert execution["usage_complete"] is True
    assert execution["call_log"] == [
        {"stage": "screening", "model": "model-x", "input_tokens": 30, "output_tokens": 12}]


def test_missing_usage_marks_incomplete_and_logs_none_not_zero():
    usage_tracker, execution = tracker()
    usage_tracker.record_openai_response(SimpleNamespace(model="model-x", usage=None), "assessment")
    assert execution["usage_complete"] is False
    assert execution["call_log"] == [
        {"stage": "assessment", "model": "model-x", "input_tokens": None, "output_tokens": None}]
    assert (execution["api_calls"], execution["tokens_used"]) == (1, 0)


def test_openalex_call_counted_as_retrieval_and_logged():
    usage_tracker, execution = tracker()
    usage_tracker.record_openalex_call()
    assert (execution["api_calls"], execution["retrieval_calls"]) == (1, 1)
    assert execution["call_log"] == [
        {"stage": "openalex", "model": None, "input_tokens": None, "output_tokens": None}]


def test_execution_without_call_log_is_not_given_one():
    # The baseline shares the OpenAlex recorder; its execution dict has no call_log.
    execution = {"api_calls": 0, "tokens_used": 0, "retrieval_calls": 0}
    APIUsageTracker(execution, UsageLimits()).record_openalex_call()
    assert execution == {"api_calls": 1, "tokens_used": 0, "retrieval_calls": 1}
