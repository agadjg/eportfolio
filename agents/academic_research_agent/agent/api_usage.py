
# Centralised API usage tracking for the research agent

from dataclasses import dataclass


class BudgetExceededError(Exception):
    """Raised when the agent cannot make another API call."""
    pass


@dataclass
class UsageLimits:
    max_iterations: int = 2
    max_api_calls: int = 20
    max_tokens: int = 15000
    max_results_per_query: int = 3


class APIUsageTracker:
    """Track API requests and actual OpenAI token consumption."""

    def __init__(self, execution_state: dict, limits: UsageLimits):
        self.execution = execution_state
        self.limits = limits

    def check_budget(self):
        """Check whether another API request is permitted."""

        if self.execution["api_calls"] >= self.limits.max_api_calls:
            raise BudgetExceededError("API call limit reached.")

        if self.execution["tokens_used"] >= self.limits.max_tokens:
            raise BudgetExceededError("Token limit reached.")

    # Early test runs showed the adaptive agent cost more than the baseline and nothing recorded
    # how, so every call is logged here with its stage, model and tokens. The log is written
    # only when the execution state has a call_log (the adaptive ResearchState does; the
    # baseline's execution dict does not, so baseline output is unchanged). Limitation: a failed
    # or refused call returns no response, so it is neither counted nor logged.

    def _log_call(self, stage, model=None, input_tokens=None, output_tokens=None):
        log = self.execution.get("call_log")
        if log is not None:
            log.append({"stage": stage, "model": model,
                        "input_tokens": input_tokens, "output_tokens": output_tokens})

    def record_openalex_call(self):
        """Record one OpenAlex API request."""

        self.execution["api_calls"] += 1
        # Counted apart so estimate_cost can price retrieval and LLM calls separately.
        self.execution["retrieval_calls"] = self.execution.get("retrieval_calls", 0) + 1
        self._log_call("openalex")

    def record_openai_response(self, response, stage):
        """Record one OpenAI request: totals, input/output split, and one call_log entry."""

        self.execution["api_calls"] += 1

        usage = getattr(response, "usage", None)
        input_tokens = output_tokens = None

        if usage is not None:
            self.execution["tokens_used"] += (
                getattr(usage, "total_tokens", 0) or 0
            )
            # Per the installed SDK types (ResponseUsage), output_tokens_details is a breakdown
            # of output_tokens, so reasoning tokens are already included in output_tokens and
            # are not added again. Not checked against a live response.
            input_tokens = getattr(usage, "input_tokens", None)
            output_tokens = getattr(usage, "output_tokens", None)
        if input_tokens is None or output_tokens is None:
            # Unknown usage stays None in the log and marks the cost as unknown, never 0.
            self.execution["usage_complete"] = False
        else:
            self.execution["input_tokens"] = self.execution.get("input_tokens", 0) + input_tokens
            self.execution["output_tokens"] = self.execution.get("output_tokens", 0) + output_tokens
        self._log_call(stage, getattr(response, "model", None), input_tokens, output_tokens)

    def remaining_api_calls(self):
        return max(
            0,
            self.limits.max_api_calls - self.execution["api_calls"]
        )

    def remaining_tokens(self):
        return max(
            0,
            self.limits.max_tokens - self.execution["tokens_used"]
        )