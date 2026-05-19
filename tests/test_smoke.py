"""Smoke tests for tg_vacancy_filter."""
from __future__ import annotations

import os
import tempfile

from tg_vacancy_filter.filter import _build_user_message, _extract_json
from tg_vacancy_filter.sources import Vacancy
from tg_vacancy_filter.state import get_db, is_seen, mark_seen
from tg_vacancy_filter.telegram import _format_match
from tg_vacancy_filter.filter import FilterResult


def test_package_imports():
    import tg_vacancy_filter
    assert tg_vacancy_filter.__version__


def test_extract_json_finds_object():
    text = 'Here you go: {"matches": true, "score": 8, "reason": "ok"} done.'
    assert _extract_json(text) == {"matches": True, "score": 8, "reason": "ok"}


def test_build_user_message_includes_fields():
    v = Vacancy(title="Senior Python", description="Backend role", url="https://x.test/1", source_name="HH", published=None)
    out = _build_user_message(v)
    assert "Senior Python" in out
    assert "Backend role" in out
    assert "HH" in out


def test_state_lifecycle():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        assert not is_seen(path, "https://x.test/1")
        mark_seen(path, "https://x.test/1", forwarded=True, score=8, reason="match")
        assert is_seen(path, "https://x.test/1")
    finally:
        os.unlink(path)


def test_format_match_renders():
    v = Vacancy(title="Backend Eng", description="", url="https://x.test/2", source_name="HH", published=None)
    r = FilterResult(matches=True, score=9, reason="Solid match")
    text = _format_match(v, r)
    assert "Backend Eng" in text
    assert "9/10" in text
    assert "Solid match" in text
