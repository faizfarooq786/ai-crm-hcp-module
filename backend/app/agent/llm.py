"""Groq LLM factory.

The task mandates `gemma2-9b-it` as the primary model. `llama-3.3-70b-versatile`
is available as a fallback for tool-calling / larger-context reasoning, because
smaller models occasionally emit malformed tool calls.
"""
import json
import re

from langchain_groq import ChatGroq

from ..config import settings


def get_llm(temperature: float = 0.0, fallback: bool = False) -> ChatGroq:
    model = settings.GROQ_FALLBACK_MODEL if fallback else settings.GROQ_MODEL
    return ChatGroq(
        model=model,
        temperature=temperature,
        api_key=settings.GROQ_API_KEY,
    )


def extract_json(text: str) -> dict:
    """Robustly pull the first JSON object out of an LLM response."""
    text = text.strip()
    # Strip markdown code fences if present
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    else:
        brace = re.search(r"\{.*\}", text, re.DOTALL)
        if brace:
            text = brace.group(0)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}
