"""AI-powered vacancy filtering via Anthropic Claude."""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass

from anthropic import Anthropic

from .sources import Vacancy

logger = logging.getLogger(__name__)


@dataclass
class FilterResult:
    matches: bool
    score: int
    reason: str


SYSTEM_PROMPT = """You are a vacancy filter for a job seeker. Read the vacancy and decide
whether it matches the user's criteria.

Hard criteria (ALL must match — fail any = score 0):
{hard}

Soft preferences (each matched = +1 to score):
{soft}

Score scale 0-10. 0-6 = not a match, 7-10 = match.

Respond with strict JSON only:
{{
  "matches": <true|false>,
  "score": <int 0-10>,
  "reason": "<one sentence why match or not>"
}}
"""


def _build_user_message(vacancy: Vacancy) -> str:
    return (
        f"Source: {vacancy.source_name}\n"
        f"Title: {vacancy.title}\n"
        f"URL: {vacancy.url}\n\n"
        f"Description:\n{vacancy.description}"
    )


def _extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object found in model response: {text[:500]}")
    return json.loads(match.group(0))


def classify(
    vacancy: Vacancy,
    *,
    hard_criteria: list[str],
    soft_criteria: list[str],
    threshold: int,
    model: str,
    api_key: str,
) -> FilterResult:
    client = Anthropic(api_key=api_key)

    hard_block = "\n".join(f"- {c}" for c in hard_criteria)
    soft_block = "\n".join(f"- {c}" for c in soft_criteria)

    response = client.messages.create(
        model=model,
        max_tokens=300,
        system=SYSTEM_PROMPT.format(hard=hard_block, soft=soft_block),
        messages=[{"role": "user", "content": _build_user_message(vacancy)}],
    )

    text = "".join(block.text for block in response.content if hasattr(block, "text"))
    data = _extract_json(text)

    score = int(data.get("score", 0))
    matches = bool(data.get("matches", False)) and score >= threshold

    return FilterResult(
        matches=matches,
        score=score,
        reason=data.get("reason", "")[:500],
    )
