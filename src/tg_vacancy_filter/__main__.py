"""Entry point. Usage: python -m tg_vacancy_filter --config config.yaml"""
import argparse
import logging
import os
import sys
import time

import yaml
from dotenv import load_dotenv

from .filter import classify
from .sources import fetch_all
from .state import is_seen, mark_seen
from .telegram import send_match


def run_once(config: dict, *, env: dict, dry_run: bool, db_path: str) -> int:
    log = logging.getLogger("tg-vacancy-filter")
    vacancies = fetch_all(config["sources"])
    log.info("Fetched %d vacancies across %d sources", len(vacancies), len(config["sources"]))

    matched = 0
    for vacancy in vacancies:
        if not vacancy.url:
            continue
        if is_seen(db_path, vacancy.url):
            continue

        try:
            result = classify(
                vacancy,
                hard_criteria=config["criteria"]["hard"],
                soft_criteria=config["criteria"].get("soft", []),
                threshold=config.get("score_threshold", 7),
                model=config.get("model", "claude-haiku-4-5"),
                api_key=env["ANTHROPIC_API_KEY"],
            )
        except Exception as e:
            log.warning("Classification failed for %s: %s", vacancy.url, e)
            continue

        if result.matches and not dry_run:
            send_match(vacancy, result, bot_token=env["TELEGRAM_BOT_TOKEN"], chat_id=env["TELEGRAM_CHAT_ID"])
            matched += 1
        elif result.matches and dry_run:
            log.info("MATCH (dry-run): %s score=%d reason=%s", vacancy.title[:60], result.score, result.reason)
            matched += 1

        mark_seen(db_path, vacancy.url, forwarded=result.matches, score=result.score, reason=result.reason)

    log.info("Run complete: %d matches", matched)
    return matched


def main() -> None:
    parser = argparse.ArgumentParser(prog="tg-vacancy-filter")
    parser.add_argument("--config", required=True)
    parser.add_argument("--dry-run", action="store_true", help="Don't send to Telegram, just log")
    parser.add_argument("--loop", action="store_true", help="Poll forever (uses poll_interval_minutes)")
    parser.add_argument("--db", default="state.db", help="Path to SQLite state file")
    args = parser.parse_args()

    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s | %(message)s")

    with open(args.config) as f:
        config = yaml.safe_load(f)

    env = {
        "TELEGRAM_BOT_TOKEN": os.environ.get("TELEGRAM_BOT_TOKEN", ""),
        "TELEGRAM_CHAT_ID": os.environ.get("TELEGRAM_CHAT_ID", ""),
        "ANTHROPIC_API_KEY": os.environ.get("ANTHROPIC_API_KEY", ""),
    }
    missing = [k for k, v in env.items() if not v]
    if missing and not args.dry_run:
        print(f"ERROR: missing env vars: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)

    if args.loop:
        interval = max(10, int(config.get("poll_interval_minutes", 60)))
        log = logging.getLogger("tg-vacancy-filter")
        log.info("Looping every %d minutes", interval)
        while True:
            run_once(config, env=env, dry_run=args.dry_run, db_path=args.db)
            time.sleep(interval * 60)
    else:
        run_once(config, env=env, dry_run=args.dry_run, db_path=args.db)


if __name__ == "__main__":
    main()
