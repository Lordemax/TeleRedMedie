# Telegram Subreddit Media Bot Plan

## Summary
- Build a separate Python 3.11 Telegram bot in this workspace rather than extending the existing group-management bot.
- Restrict `/addsubreddit <name>` to one configured owner Telegram user ID.
- Allow `/subreddit` for everyone, using the owner-managed saved subreddit list.
- Persist subreddit names locally in SQLite and return one random valid media post from a saved subreddit.

## Key Changes
- Create a new bot package with a small entrypoint, config loader, Telegram handlers, Reddit client, and SQLite storage layer.
- Add env/config support for:
  - `TELEGRAM_BOT_TOKEN`
  - `OWNER_TELEGRAM_USER_ID`
  - `BOT_DATA_DIR` or equivalent DB path
  - `REDDIT_USER_AGENT`
- Add `/start` and `/help` with short usage text.
- Implement `/addsubreddit <name>`:
  - Owner-only.
  - Normalize input by stripping leading `r/`.
  - Save unique subreddit names.
  - Reply `Saved <name>.`
  - On bad usage, reply with a short help message.
- Implement `/subreddit`:
  - Load saved subreddits.
  - Randomize subreddit order each request.
  - For each subreddit, fetch candidate posts from Reddit JSON listing endpoints.
  - Ignore text-only posts and posts without usable media.
  - Accept image, hosted video, GIF, and Reddit-hosted animated media.
  - Skip subreddits with no valid media and continue until one valid post is found.
  - Send the media plus a short caption with subreddit/post title when helpful.
  - If nothing valid is found anywhere, reply with a clear failure message.
- Keep Telegram output simple and short.

## Public Interfaces / Behavior
- Commands:
  - `/start`
  - `/help`
  - `/addsubreddit <name>`
  - `/subreddit`
- Storage:
  - SQLite table for saved subreddit names, unique by normalized name.
- Reddit fetch behavior:
  - Use Reddit’s public JSON endpoints with a custom `User-Agent`.
  - Prefer a small candidate pool from `hot` or `top` posts and choose a random valid media item from the filtered results.
- Media send rules:
  - Send photo for direct image URLs.
  - Send animation for GIF/animated GIF where Telegram supports it.
  - Send video for Reddit-hosted or direct video URLs.
  - Fall back to post URL text only if no direct Telegram-sendable media exists for that post, otherwise treat as invalid and keep searching.

## Test Plan
- Owner can add a valid subreddit and gets `Saved <name>.`
- Duplicate subreddit add does not create another row and returns a clear already-saved message.
- Non-owner using `/addsubreddit` gets a short unauthorized message.
- `/addsubreddit` with no argument shows the short help text.
- `/subreddit` with no saved subreddits reports that none are configured.
- `/subreddit` returns a photo from an image post.
- `/subreddit` returns a video/GIF when the chosen valid post is animated media.
- `/subreddit` skips a saved subreddit that has only text posts or unusable media and tries the next one.
- `/subreddit` reports a clear failure when all saved subreddits are exhausted with no valid media.
- Reddit/network error on one subreddit does not crash the bot and still tries others.

## Assumptions
- “Owner” means one Telegram user ID configured in environment, not chat-admin detection.
- `/subreddit` is available to all users.
- A separate bot package and separate SQLite DB should be created in this repo.
- Initial implementation targets public subreddits only.
- First version will not add remove/list commands unless requested later.
