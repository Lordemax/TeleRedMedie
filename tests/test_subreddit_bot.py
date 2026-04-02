from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from telegram_subreddit_bot.db import Database
from telegram_subreddit_bot.handlers import BotHandlers
from telegram_subreddit_bot.reddit import MEDIA_ANIMATION, MEDIA_IMAGE, MEDIA_VIDEO, RedditClient


class HandlerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.handlers = BotHandlers(settings=None, db=None, reddit=None)  # type: ignore[arg-type]

    def test_normalize_subreddit_name(self) -> None:
        self.assertEqual(self.handlers.normalize_subreddit_name("r/Cats"), "cats")
        self.assertEqual(self.handlers.normalize_subreddit_name("/r/dogs"), "dogs")
        self.assertIsNone(self.handlers.normalize_subreddit_name("bad name"))


class RedditClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = RedditClient(user_agent="test-agent")

    def test_extract_image_post(self) -> None:
        post = self.client.extract_media_post(
            {
                "subreddit": "cats",
                "title": "Cat",
                "permalink": "/r/cats/comments/1/cat",
                "url_overridden_by_dest": "https://i.redd.it/cat.jpg",
            }
        )
        self.assertIsNotNone(post)
        assert post is not None
        self.assertEqual(post.media_type, MEDIA_IMAGE)

    def test_extract_video_post(self) -> None:
        post = self.client.extract_media_post(
            {
                "subreddit": "cats",
                "title": "Cat video",
                "permalink": "/r/cats/comments/1/video",
                "is_video": True,
                "media": {
                    "reddit_video": {"fallback_url": "https://v.redd.it/cat/DASH_720.mp4"}
                },
            }
        )
        self.assertIsNotNone(post)
        assert post is not None
        self.assertEqual(post.media_type, MEDIA_VIDEO)

    def test_extract_gif_post(self) -> None:
        post = self.client.extract_media_post(
            {
                "subreddit": "cats",
                "title": "Cat gif",
                "permalink": "/r/cats/comments/1/gif",
                "url_overridden_by_dest": "https://i.imgur.com/cat.gif",
            }
        )
        self.assertIsNotNone(post)
        assert post is not None
        self.assertEqual(post.media_type, MEDIA_ANIMATION)


class DatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_add_and_list_subreddits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db = Database(Path(tmp_dir) / "bot.sqlite3")
            await db.initialize()
            self.assertTrue(await db.add_subreddit("cats"))
            self.assertFalse(await db.add_subreddit("cats"))
            rows = await db.list_subreddits()
            self.assertEqual([row.name for row in rows], ["cats"])


if __name__ == "__main__":
    unittest.main()
