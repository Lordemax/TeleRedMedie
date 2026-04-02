from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(slots=True)
class Settings:
    token: str
    owner_telegram_user_id: int
    data_dir: Path
    database_path: Path
    reddit_user_agent: str
    log_level: str = "INFO"
    reddit_post_limit: int = 25


def load_settings() -> Settings:
    load_dotenv()

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN environment variable.")

    owner_value = os.getenv("OWNER_TELEGRAM_USER_ID", "").strip()
    if not owner_value:
        raise RuntimeError("Missing OWNER_TELEGRAM_USER_ID environment variable.")
    try:
        owner_telegram_user_id = int(owner_value)
    except ValueError as exc:
        raise RuntimeError("OWNER_TELEGRAM_USER_ID must be an integer.") from exc

    root_dir = Path(__file__).resolve().parents[1]
    data_dir = Path(os.getenv("SUBREDDIT_BOT_DATA_DIR", root_dir / "data")).resolve()
    database_path = Path(
        os.getenv("SUBREDDIT_BOT_DB_PATH", data_dir / "telegram_subreddit_bot.sqlite3")
    ).resolve()

    reddit_user_agent = os.getenv(
        "REDDIT_USER_AGENT",
        "telegram-subreddit-media-bot/1.0",
    ).strip()
    if not reddit_user_agent:
        raise RuntimeError("Missing REDDIT_USER_AGENT environment variable.")

    data_dir.mkdir(parents=True, exist_ok=True)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    return Settings(
        token=token,
        owner_telegram_user_id=owner_telegram_user_id,
        data_dir=data_dir,
        database_path=database_path,
        reddit_user_agent=reddit_user_agent,
        log_level=os.getenv("SUBREDDIT_BOT_LOG_LEVEL", "INFO").upper(),
        reddit_post_limit=max(int(os.getenv("REDDIT_POST_LIMIT", "25")), 5),
    )
