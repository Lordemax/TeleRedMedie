from __future__ import annotations

import logging

from telegram.ext import Application, ApplicationBuilder, CommandHandler

from .config import load_settings
from .db import Database
from .handlers import BotHandlers
from .reddit import RedditClient


def build_application() -> Application:
    settings = load_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    database = Database(settings.database_path)
    reddit = RedditClient(
        user_agent=settings.reddit_user_agent,
        post_limit=settings.reddit_post_limit,
    )
    handlers = BotHandlers(settings=settings, db=database, reddit=reddit)

    application = (
        ApplicationBuilder()
        .token(settings.token)
        .post_init(handlers.on_startup)
        .post_shutdown(handlers.on_shutdown)
        .build()
    )
    application.bot_data["settings"] = settings
    application.bot_data["db"] = database
    application.bot_data["reddit"] = reddit

    application.add_handler(CommandHandler("start", handlers.start))
    application.add_handler(CommandHandler("help", handlers.help_command))
    application.add_handler(CommandHandler("addsubreddit", handlers.add_subreddit))
    application.add_handler(CommandHandler("subreddit", handlers.subreddit))
    return application


def main() -> None:
    application = build_application()
    application.run_polling(allowed_updates=None)
