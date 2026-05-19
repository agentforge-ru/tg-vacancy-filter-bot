# tg-vacancy-filter-bot

[![CI](https://github.com/agentforge-ru/tg-vacancy-filter-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/agentforge-ru/tg-vacancy-filter-bot/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A **Telegram bot for vacancy monitoring with AI-filtering** — watches a list of job sources (HH RSS, Telegram channels, custom URLs), runs each posting through Claude with your personal criteria, forwards only the matches to you.

> Stop scrolling through 200 vacancy posts a day to find 3 relevant ones. Let an AI assistant pre-filter and only ping you on the matches.

---

## 🇷🇺 На русском

**Кому это подойдёт:**
- Ты **ищешь работу** и хочешь чтобы AI отбирал только релевантные вакансии (по стеку, грейду, формату, локации)
- Ты **рекрутер** и хочешь автоматизированный pre-screening входящего потока
- У тебя **активный поиск** + 3-10 источников (HH, Хабр Карьера, Telegram-каналы) — задолбала ручная фильтрация

**Что внутри:** Python-скрипт ~500 строк, поллит источники по cron, прогоняет каждую новую вакансию через Claude API с твоими критериями (текстовый prompt), форвардит совпадения в твой личный Telegram через бота.

**Source types:** HH.ru RSS, Хабр Карьера RSS, Telegram channel scraping (через user-mode либо канал-форвардер).

**Заказать кастомную версию** (например: AI-фильтр клиентских лидов, мониторинг тендеров на Wildberries/Ozon, отбор B2B-предложений, твой специфический use case): [Kwork → agentforge_ru](https://kwork.ru/user/agentforge_ru) — от 4 500 ₽, сроки 3-5 дней.

---

## How it works

```
[ HH.ru RSS  ]  ──┐
[ Habr Career RSS ]  ──┼──>  [ Fetch + dedupe ]  ──>  [ Claude AI filter ]  ──>  [ Telegram delivery ]
[ Custom URLs ]  ──┘                                  (your criteria prompt)        (your chat)
```

Each new vacancy is sent to Claude with a structured prompt:
- Your hard criteria (stack, level, format, location, salary range)
- Your soft preferences ("interesting industries", "team size you like")
- The full vacancy text

Claude returns `{"matches": true/false, "reason": "...", "score": 1-10}`. Only `matches=true` posts get forwarded.

## Features

- ✅ Multi-source: HH.ru RSS, Habr Career RSS, arbitrary URLs with feed format
- ✅ Persistent state (SQLite) — won't re-send the same vacancy
- ✅ Configurable criteria via YAML (no code change to adjust filter)
- ✅ Score threshold — only matches with score ≥ N are forwarded
- ✅ Daily summary mode — instead of real-time, get a once-a-day digest
- ✅ Dry-run mode for tuning your criteria

## Installation

```bash
git clone https://github.com/agentforge-ru/tg-vacancy-filter-bot
cd tg-vacancy-filter-bot
pip install -e .
```

## Setup

### 1. Telegram bot

[@BotFather](https://t.me/BotFather) → `/newbot` → save token.

### 2. Your chat ID

Message your bot anything, then visit `https://api.telegram.org/bot<TOKEN>/getUpdates`, find `"chat":{"id":...}`.

### 3. Anthropic API key

https://console.anthropic.com → API Keys → Create. Cost per vacancy classified: ~$0.001 with Haiku.

### 4. Configure

`.env`:
```
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
ANTHROPIC_API_KEY=...
```

`config.yaml` (see `examples/config.example.yaml`):
```yaml
sources:
  - type: rss
    url: https://hh.ru/search/vacancy.rss?text=python+backend
  - type: rss
    url: https://career.habr.com/vacancies/rss?q=python

criteria:
  hard:
    - "Stack must include Python and one of: FastAPI, Django, Flask"
    - "Level: middle or senior, NOT junior"
    - "Format: remote-friendly (full remote, hybrid, or remote-OK)"
    - "Location: Russia, CIS, or remote-EU acceptable"
  soft:
    - "B2B SaaS or developer tools companies preferred"
    - "Avoid pure crypto / gambling / adtech"

score_threshold: 7
model: claude-haiku-4-5
poll_interval_minutes: 60
```

### 5. Run

```bash
python -m tg_vacancy_filter --config config.yaml
```

Or schedule via cron / docker-compose (see `examples/`).

## Sample filtered output

What you get in Telegram instead of 200 raw vacancies:

```
🎯 New match — score 9/10

Senior Python Engineer at Acme SaaS
💰 ~350-500k ₽ · 🌍 Remote · 🏢 50 people

Why this matches you:
- Stack: Python + FastAPI + Postgres + Kubernetes ✓
- Level: 5+ years experience ✓
- Format: full-remote, CET overlap requested ✓
- Industry: developer tools (B2B SaaS) ✓

[Source]: https://hh.ru/vacancy/...
```

## Limitations

- **API cost grows with source volume.** 1000 vacancies / day × $0.001 = $1/day with Haiku. Switch to gpt-4o-mini if it gets out of hand.
- **HH/Habr RSS doesn't always include salary or company size.** Filter quality depends on what's in the feed.
- **Telegram channel scraping requires user-mode session.** Out of scope for this base version — you can pre-forward channels to a private channel and read that via Bot API.
- **No "remember this rejection" feature yet.** If Claude wrongly classifies a vacancy as match, you mute it but it stays gone for that listing only.

## License

MIT — see `LICENSE`.

## Author

Built by [agentforge_ru](https://github.com/agentforge-ru) — custom Claude Code subagents, MCP servers, and Telegram bots with AI logic.
