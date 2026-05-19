"""Telegram delivery."""
from __future__ import annotations

import logging

import httpx

from .filter import FilterResult
from .sources import Vacancy

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"


def _escape(text: str) -> str:
    return text.replace("*", "·").replace("_", " ").replace("[", "(").replace("]", ")")


def _format_match(vacancy: Vacancy, result: FilterResult) -> str:
    lines = [
        f"🎯 *New match — score {result.score}/10*",
        "",
        f"*{_escape(vacancy.title)}*",
        f"_{_escape(vacancy.source_name)}_",
        "",
        f"Why: {result.reason}",
        "",
        f"[Open vacancy]({vacancy.url})",
    ]
    return "\n".join(lines)


def send_match(vacancy: Vacancy, result: FilterResult, *, bot_token: str, chat_id: str | int) -> None:
    text = _format_match(vacancy, result)
    url = f"{TELEGRAM_API}/bot{bot_token}/sendMessage"

    with httpx.Client(timeout=30) as client:
        response = client.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text[:4000],
                "parse_mode": "Markdown",
                "disable_web_page_preview": False,
            },
        )
        response.raise_for_status()
    logger.info("Sent match: %s (score=%d)", vacancy.title[:60], result.score)
