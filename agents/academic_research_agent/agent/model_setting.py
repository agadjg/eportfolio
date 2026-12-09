"""One place for the OpenAI model name used by every LLM stage."""

import os

# OpenAI retires gpt-4o-mini from its API on 14 January 2027. The name was hard-coded in five
# places, so it is now read here once: OPENAI_MODEL overrides it, otherwise this default applies.
DEFAULT_MODEL = "gpt-4o-mini"


def model_name() -> str:
    """Return OPENAI_MODEL if set, else DEFAULT_MODEL. Read at call time so a loaded .env applies;
    an empty value, as copied from .env.example, counts as unset."""
    return os.environ.get("OPENAI_MODEL", "").strip() or DEFAULT_MODEL
