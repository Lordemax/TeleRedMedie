from __future__ import annotations

import logging
import re

from telegram import BotCommand, Update
from telegram.constants import ChatAction
from telegram.error import BadRequest, TelegramError
from telegram.ext import ContextTypes

from .config import Settings
from .db import Database
from .reddit import MEDIA_ANIMATION, MEDIA_IMAGE, MEDIA_VIDEO, MediaPost, RedditClient


LOGGER = logging.getLogger(__name__)
SUBREDDIT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_]{1,20}$")


class BotHandlers:
    def __init__(self, *, settings: Settings, db: Database, reddit: RedditClient) -> None:
        self.settings = settings
        self.db = db
        self.reddit = reddit

    async def on_startup(self, app) -> None:
        await self.db.initialize()
        await app.bot.set_my_commands(
            [
                BotCommand("start", "Show bot info"),
                BotCommand("help", "Show help"),
                BotCommand("addsubreddit", "Save a subreddit"),
                BotCommand("subreddit", "Send random media"),
            ]
        )
        LOGGER.info("Telegram subreddit bot is ready.")

    async def on_shutdown(self, _) -> None:
        LOGGER.info("Telegram subreddit bot is shutting down.")

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        del context
        message = update.effective_message
        if not message:
            return
        await message.reply_text("Use /help. Owner can save subreddits with /addsubreddit.")

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        del context
        message = update.effective_message
        if not message:
            return
        await message.reply_text(
            "Commands:\n"
            "/addsubreddit <name> - owner only\n"
            "/subreddit - send one random media post"
        )

    async def add_subreddit(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        message = update.effective_message
        user = update.effective_user
        if not message or user is None:
            return
        if user.id != self.settings.owner_telegram_user_id:
            await message.reply_text("Only the owner can add subreddits.")
            return
        if not context.args:
            await message.reply_text("Usage: /addsubreddit <name>")
            return

        normalized = self.normalize_subreddit_name(context.args[0])
        if normalized is None:
            await message.reply_text("Usage: /addsubreddit <name>")
            return

        created = await self.db.add_subreddit(normalized)
        if created:
            await message.reply_text(f"Saved {normalized}.")
            return
        await message.reply_text(f"{normalized} is already saved.")

    async def subreddit(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        message = update.effective_message
        if not message:
            return

        saved = await self.db.list_subreddits()
        if not saved:
            await message.reply_text("No subreddits have been saved yet.")
            return

        await context.bot.send_chat_action(chat_id=message.chat_id, action=ChatAction.UPLOAD_PHOTO)
        posts = await self.reddit.list_candidate_posts([entry.name for entry in saved])
        if not posts:
            await message.reply_text("I could not find a media post right now.")
            return

        for post in posts:
            try:
                await self.send_media(message, post)
                return
            except (BadRequest, TelegramError):
                LOGGER.exception("Failed to send media for %s", post.post_url)

        await message.reply_text("I could not send a media post right now.")

    async def send_media(self, message, post: MediaPost) -> None:
        caption = self.build_caption(post)
        if post.media_type == MEDIA_IMAGE:
            await message.reply_photo(photo=post.media_url, caption=caption)
            return
        if post.media_type == MEDIA_ANIMATION:
            await message.reply_animation(animation=post.media_url, caption=caption)
            return
        if post.media_type == MEDIA_VIDEO:
            await message.reply_video(video=post.media_url, caption=caption)
            return
        await message.reply_text(post.post_url)

    def normalize_subreddit_name(self, raw: str) -> str | None:
        name = raw.strip()
        if not name:
            return None
        name = name.removeprefix("r/").removeprefix("/r/").strip()
        return name.lower() if SUBREDDIT_RE.fullmatch(name) else None

    def build_caption(self, post: MediaPost) -> str:
        title = post.title.strip()
        if len(title) > 180:
            title = f"{title[:177]}..."
        return f"r/{post.subreddit}\n{title}"
