# TeleReddit

Telegram bot in Python 3.11 that lets the owner save subreddit names and lets anyone request one random media post.

## Commands

- `/start`
- `/help`
- `/addsubreddit <name>` owner only
- `/subreddit`

## Behavior

- Saves subreddit names in SQLite.
- Picks from the saved subreddits when `/subreddit` is used.
- Uses only posts with images, videos, or GIFs.
- Skips subreddits with no valid media posts.
- Replies clearly when nothing usable is found.

## Setup

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

## Environment

Required:

- `TELEGRAM_BOT_TOKEN`
- `OWNER_TELEGRAM_USER_ID`
- `REDDIT_USER_AGENT`

Optional:

- `SUBREDDIT_BOT_DATA_DIR`
- `SUBREDDIT_BOT_DB_PATH`
- `SUBREDDIT_BOT_LOG_LEVEL`
- `REDDIT_POST_LIMIT`
