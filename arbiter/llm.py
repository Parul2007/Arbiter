"""Picks the language model from whichever API key is set."""

import os
from functools import lru_cache

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

# provider: (key, model)
MODELS = {
    "anthropic": ("ANTHROPIC_API_KEY", "claude-haiku-4-5"),
    "gemini": ("GEMINI_API_KEY", "gemini-3.5-flash-lite"),
    "openai": ("OPENAI_API_KEY", "gpt-5.6-luna"),
}


class MissingKeyError(RuntimeError):
    pass


def provider() -> str:
    for name, (key, _) in MODELS.items():
        if os.getenv(key):
            return name
    raise MissingKeyError("No API key found. Set ANTHROPIC_API_KEY, GEMINI_API_KEY (free) or OPENAI_API_KEY")


@lru_cache
def get_llm():
    name = provider()
    key, model = MODELS[name]
    model = os.getenv("ARBITER_MODEL") or model

    if name == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(model=model, temperature=0, max_tokens=8000, max_retries=5, timeout=120)

    from langchain_openai import ChatOpenAI

    extra = {"base_url": GEMINI_URL} if name == "gemini" else {}
    return ChatOpenAI(model=model, api_key=os.environ[key], temperature=0, max_retries=5, timeout=120, **extra)
