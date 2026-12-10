"""One place for the OpenAI model settings used by every LLM stage."""

import os

# OpenAI retires gpt-4o-mini from its API on 14 January 2027. The name was hard-coded in five
# places, so it is now read here once: OPENAI_MODEL overrides it, otherwise this default applies.
DEFAULT_MODEL = "gpt-4o-mini"


def model_name() -> str:
    """Return OPENAI_MODEL if set, else DEFAULT_MODEL. Read at call time so a loaded .env applies;
    an empty value, as copied from .env.example, counts as unset."""
    return os.environ.get("OPENAI_MODEL", "").strip() or DEFAULT_MODEL


# Smoke test: gpt-6-luna rejected temperature 0. OPENAI_REASONING_EFFORT lets a retest send a
# reasoning effort (for example "none") with every call; when unset nothing extra is sent, so
# gpt-4o-mini requests stay exactly as before.
def reasoning_effort() -> str | None:
    """Return OPENAI_REASONING_EFFORT if set and not blank, else None. Read at call time."""
    return os.environ.get("OPENAI_REASONING_EFFORT", "").strip() or None


def reasoning_options() -> dict:
    """Extra arguments for Responses API calls: empty unless the setting is set."""
    effort = reasoning_effort()
    return {"reasoning": {"effort": effort}} if effort else {}


def chat_reasoning_options() -> dict:
    """Extra arguments for Chat Completions calls, which take a top-level reasoning_effort."""
    effort = reasoning_effort()
    return {"reasoning_effort": effort} if effort else {}
