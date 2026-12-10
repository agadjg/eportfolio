"""One place for the OpenAI model settings used by every LLM stage."""

import os

# OpenAI retires gpt-4o-mini from its API on 14 January 2027. The smoke tests in
# evidence/smoke_test_gpt6luna ran every LLM stage on gpt-6-luna, so it is the default;
# OPENAI_MODEL overrides it.
DEFAULT_MODEL = "gpt-6-luna"

# gpt-6-luna rejected temperature 0 on its own and accepted it with reasoning effort "none"
# (evidence/smoke_test_gpt6luna), so "none" is sent by default. Models such as gpt-4o-mini take no
# reasoning parameter; for them OPENAI_REASONING_EFFORT=off sends none at all.
DEFAULT_REASONING_EFFORT = "none"
REASONING_OFF = "off"


def model_name() -> str:
    """Return OPENAI_MODEL if set, else DEFAULT_MODEL. Read at call time so a loaded .env applies;
    an empty value, as copied from .env.example, counts as unset."""
    return os.environ.get("OPENAI_MODEL", "").strip() or DEFAULT_MODEL


def reasoning_effort() -> str | None:
    """Return OPENAI_REASONING_EFFORT, DEFAULT_REASONING_EFFORT when unset or blank, or None for
    "off" (any case), meaning no reasoning parameter is sent. Read at call time."""
    value = os.environ.get("OPENAI_REASONING_EFFORT", "").strip() or DEFAULT_REASONING_EFFORT
    return None if value.lower() == REASONING_OFF else value


def reasoning_options() -> dict:
    """Extra arguments for Responses API calls: empty when the effort is off."""
    effort = reasoning_effort()
    return {"reasoning": {"effort": effort}} if effort else {}


def chat_reasoning_options() -> dict:
    """Extra arguments for Chat Completions calls, which take a top-level reasoning_effort."""
    effort = reasoning_effort()
    return {"reasoning_effort": effort} if effort else {}
