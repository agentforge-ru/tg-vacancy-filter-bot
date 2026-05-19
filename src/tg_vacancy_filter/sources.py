"""Source fetching: RSS feeds for now."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import feedparser

logger = logging.getLogger(__name__)


@dataclass
class Vacancy:
    title: str
    description: str
    url: str
    source_name: str
    published: datetime | None


def _parse_published(entry) -> datetime | None:
    for attr in ("published_parsed", "updated_parsed"):
        ts = getattr(entry, attr, None)
        if ts is not None:
            return datetime(*ts[:6], tzinfo=timezone.utc)
    return None


def fetch_rss(source_url: str, source_name: str) -> list[Vacancy]:
    try:
        parsed = feedparser.parse(source_url)
    except Exception as e:
        logger.warning("Failed to parse %s: %s", source_url, e)
        return []

    out: list[Vacancy] = []
    for entry in parsed.entries:
        out.append(
            Vacancy(
                title=entry.get("title", "(no title)").strip(),
                description=entry.get("summary", "").strip()[:3000],
                url=entry.get("link", "").strip(),
                source_name=source_name,
                published=_parse_published(entry),
            )
        )
    return out


def fetch_all(sources: list[dict]) -> list[Vacancy]:
    out: list[Vacancy] = []
    for source in sources:
        if source.get("type") == "rss":
            out.extend(fetch_rss(source["url"], source.get("name", source["url"])))
        else:
            logger.warning("Unknown source type: %s", source.get("type"))
    return out
