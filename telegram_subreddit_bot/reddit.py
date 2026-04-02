from __future__ import annotations

import asyncio
import html
import json
import random
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


MEDIA_IMAGE = "image"
MEDIA_VIDEO = "video"
MEDIA_ANIMATION = "animation"
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
ANIMATION_EXTENSIONS = (".gif",)
VIDEO_EXTENSIONS = (".mp4", ".mov", ".webm")


class RedditError(Exception):
    """Raised when a Reddit request fails."""


@dataclass(slots=True)
class MediaPost:
    subreddit: str
    title: str
    permalink: str
    media_type: str
    media_url: str

    @property
    def post_url(self) -> str:
        return f"https://www.reddit.com{self.permalink}"


class RedditClient:
    def __init__(self, *, user_agent: str, post_limit: int = 25) -> None:
        self.user_agent = user_agent
        self.post_limit = post_limit

    async def list_candidate_posts(self, subreddit_names: list[str]) -> list[MediaPost]:
        shuffled = subreddit_names[:]
        random.shuffle(shuffled)
        candidates: list[MediaPost] = []
        for subreddit in shuffled:
            try:
                posts = await self.fetch_media_posts(subreddit)
            except RedditError:
                continue
            if posts:
                random.shuffle(posts)
                candidates.extend(posts)
        return candidates

    async def fetch_media_posts(self, subreddit: str) -> list[MediaPost]:
        seen: set[str] = set()
        results: list[MediaPost] = []
        for listing in ("hot", "top"):
            payload = await self.fetch_listing(subreddit, listing)
            children = payload.get("data", {}).get("children", [])
            for child in children:
                post = self.extract_media_post(child.get("data", {}))
                if post is None or post.permalink in seen:
                    continue
                seen.add(post.permalink)
                results.append(post)
        return results

    async def fetch_listing(self, subreddit: str, listing: str) -> dict[str, Any]:
        url = (
            f"https://www.reddit.com/r/{quote(subreddit)}/{listing}.json"
            f"?raw_json=1&limit={self.post_limit}&t=week"
        )
        request = Request(
            url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "application/json",
            },
        )
        try:
            return await asyncio.to_thread(self._load_json, request)
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RedditError(f"Failed to fetch {subreddit}.") from exc

    def _load_json(self, request: Request) -> dict[str, Any]:
        with urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))

    def extract_media_post(self, data: dict[str, Any]) -> MediaPost | None:
        if not data or data.get("removed_by_category"):
            return None

        subreddit = str(data.get("subreddit", "")).strip()
        title = str(data.get("title", "")).strip() or f"r/{subreddit}"
        permalink = str(data.get("permalink", "")).strip()
        if not subreddit or not permalink:
            return None

        media = self._extract_media(data)
        if media is None:
            return None

        return MediaPost(
            subreddit=subreddit,
            title=title,
            permalink=permalink,
            media_type=media["media_type"],
            media_url=media["media_url"],
        )

    def _extract_media(self, data: dict[str, Any]) -> dict[str, str] | None:
        # Favor direct Reddit-hosted video when available.
        reddit_video = (
            data.get("media", {}).get("reddit_video")
            or data.get("secure_media", {}).get("reddit_video")
            or data.get("preview", {}).get("reddit_video_preview")
        )
        if isinstance(reddit_video, dict):
            url = self._clean_url(reddit_video.get("fallback_url"))
            if url:
                media_type = MEDIA_ANIMATION if data.get("is_gif") else MEDIA_VIDEO
                return {"media_type": media_type, "media_url": url}

        gallery_url = self._extract_gallery_image(data)
        if gallery_url:
            return {"media_type": MEDIA_IMAGE, "media_url": gallery_url}

        url_overridden = self._clean_url(data.get("url_overridden_by_dest"))
        url = self._clean_url(data.get("url"))
        for candidate in (url_overridden, url):
            if not candidate:
                continue
            path = urlsplit(candidate).path.lower()
            if path.endswith(IMAGE_EXTENSIONS):
                return {"media_type": MEDIA_IMAGE, "media_url": candidate}
            if path.endswith(ANIMATION_EXTENSIONS):
                return {"media_type": MEDIA_ANIMATION, "media_url": candidate}
            if path.endswith(".gifv"):
                return {"media_type": MEDIA_VIDEO, "media_url": f"{candidate[:-5]}.mp4"}
            if path.endswith(VIDEO_EXTENSIONS):
                return {"media_type": MEDIA_VIDEO, "media_url": candidate}

        preview_image = self._extract_preview_image(data)
        if preview_image:
            return {"media_type": MEDIA_IMAGE, "media_url": preview_image}

        return None

    def _extract_gallery_image(self, data: dict[str, Any]) -> str | None:
        media_metadata = data.get("media_metadata")
        gallery_data = data.get("gallery_data", {})
        items = gallery_data.get("items", [])
        if not isinstance(media_metadata, dict) or not isinstance(items, list):
            return None
        for item in items:
            media_id = item.get("media_id")
            if not media_id:
                continue
            meta = media_metadata.get(media_id, {})
            if not isinstance(meta, dict):
                continue
            source = meta.get("s", {})
            if not isinstance(source, dict):
                continue
            url = self._clean_url(source.get("u"))
            if url:
                return url
        return None

    def _extract_preview_image(self, data: dict[str, Any]) -> str | None:
        images = data.get("preview", {}).get("images", [])
        if not isinstance(images, list):
            return None
        for image in images:
            source = image.get("source", {})
            if not isinstance(source, dict):
                continue
            url = self._clean_url(source.get("url"))
            if url:
                return url
        return None

    def _clean_url(self, value: Any) -> str | None:
        if not value or not isinstance(value, str):
            return None
        return html.unescape(value.strip())
