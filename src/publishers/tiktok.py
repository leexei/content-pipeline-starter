"""
TikTok Publisher

Publishes video content via the TikTok Content Posting API.

Setup:
  1. Register as a TikTok developer at developers.tiktok.com.
  2. Create an app and request Content Posting API access.
  3. Implement OAuth2 flow to obtain user access tokens.
  4. Set TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET env vars.

Reference:
  https://developers.tiktok.com/doc/content-posting-api-get-started
"""

from __future__ import annotations

import logging
import os
from typing import Any

from src.publishers import BasePublisher

logger = logging.getLogger(__name__)


class TikTokPublisher(BasePublisher):
    """Publisher for TikTok using the Content Posting API."""

    BASE_URL = "https://open.tiktokapis.com/v2"

    def __init__(self) -> None:
        self.client_key = os.getenv("TIKTOK_CLIENT_KEY", "")
        self.client_secret = os.getenv("TIKTOK_CLIENT_SECRET", "")
        self._access_token: str | None = None

    def validate_credentials(self) -> bool:
        """Check that API credentials are configured."""
        if not self.client_key or not self.client_secret:
            logger.error("TIKTOK_CLIENT_KEY or TIKTOK_CLIENT_SECRET not set")
            return False
        return True

    def authenticate(self, auth_code: str) -> None:
        """
        Exchange an authorization code for an access token.

        In production:
            import requests

            response = requests.post(
                f"{self.BASE_URL}/oauth/token/",
                data={
                    "client_key": self.client_key,
                    "client_secret": self.client_secret,
                    "code": auth_code,
                    "grant_type": "authorization_code",
                    "redirect_uri": "https://your-app.com/callback",
                },
            )
            data = response.json()
            self._access_token = data["access_token"]
        """
        logger.info("TikTok OAuth2 token exchange (stub)")
        self._access_token = "placeholder_token"

    def publish(self, content: dict[str, Any]) -> dict[str, Any]:
        """
        Upload and publish a video to TikTok using Direct Post.

        The TikTok Content Posting API flow:
          1. Initialize the upload (POST /post/publish/video/init/).
          2. Upload the video file to the provided upload URL.
          3. TikTok processes and publishes the video.

        Expected content keys:
            - title: Video title / caption
            - media_path: Local path to the video file
            - tiktok_privacy: (optional) "PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS",
                              "SELF_ONLY" (default: "SELF_ONLY")
            - tiktok_disable_comment: (optional) bool
            - tiktok_disable_duet: (optional) bool
            - tiktok_disable_stitch: (optional) bool

        Returns:
            Dict with publish_id and platform.
        """
        if not self._access_token:
            raise RuntimeError(
                "Not authenticated. Call authenticate() with an auth code first."
            )

        media_path = content.get("media_path")
        if not media_path:
            raise ValueError("media_path is required for TikTok upload")

        caption = content.get("captions", {}).get("tiktok", content.get("title", ""))
        privacy = content.get("tiktok_privacy", "SELF_ONLY")

        # Step 1: Initialize upload
        publish_id = self._init_upload(caption, privacy, content)

        # Step 2: Upload video file
        self._upload_video(publish_id, media_path)

        logger.info("TikTok publish initiated: publish_id=%s", publish_id)

        return {
            "publish_id": publish_id,
            "platform": "tiktok",
        }

    def _init_upload(
        self, caption: str, privacy: str, content: dict[str, Any]
    ) -> str:
        """
        Initialize a direct post upload.

        In production:
            import requests

            headers = {
                "Authorization": f"Bearer {self._access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            }
            body = {
                "post_info": {
                    "title": caption[:150],  # TikTok title max 150 chars
                    "privacy_level": privacy,
                    "disable_comment": content.get("tiktok_disable_comment", False),
                    "disable_duet": content.get("tiktok_disable_duet", False),
                    "disable_stitch": content.get("tiktok_disable_stitch", False),
                },
                "source_info": {
                    "source": "FILE_UPLOAD",
                },
            }
            response = requests.post(
                f"{self.BASE_URL}/post/publish/video/init/",
                headers=headers,
                json=body,
            )
            data = response.json()
            return data["data"]["publish_id"]
        """
        logger.info("TikTok upload init (stub): caption=%s", caption[:50])
        return "PLACEHOLDER_PUBLISH_ID"

    def _upload_video(self, publish_id: str, media_path: str) -> None:
        """
        Upload the video file to TikTok's upload URL.

        In production, use the upload_url returned from init:
            with open(media_path, "rb") as f:
                requests.put(upload_url, data=f, headers={
                    "Content-Type": "video/mp4",
                })
        """
        logger.info("TikTok video upload (stub): file=%s", media_path)
