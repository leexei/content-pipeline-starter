"""
YouTube Publisher

Publishes video content via the YouTube Data API v3.

Setup:
  1. Create a project in Google Cloud Console.
  2. Enable YouTube Data API v3.
  3. Create OAuth2 credentials (Desktop app type).
  4. Set YOUTUBE_CLIENT_ID and YOUTUBE_CLIENT_SECRET env vars.

Reference:
  https://developers.google.com/youtube/v3/docs/videos/insert
"""

from __future__ import annotations

import logging
import os
from typing import Any

from src.publishers import BasePublisher

logger = logging.getLogger(__name__)


class YouTubePublisher(BasePublisher):
    """Publisher for YouTube using the Data API v3."""

    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

    def __init__(self) -> None:
        self.client_id = os.getenv("YOUTUBE_CLIENT_ID", "")
        self.client_secret = os.getenv("YOUTUBE_CLIENT_SECRET", "")
        self._credentials = None

    def validate_credentials(self) -> bool:
        """Check that OAuth2 credentials are configured."""
        if not self.client_id or not self.client_secret:
            logger.error("YOUTUBE_CLIENT_ID or YOUTUBE_CLIENT_SECRET not set")
            return False
        return True

    def authenticate(self) -> None:
        """
        Run the OAuth2 flow to obtain credentials.

        In production, use google-auth-oauthlib:

            from google_auth_oauthlib.flow import InstalledAppFlow

            flow = InstalledAppFlow.from_client_config(
                {
                    "installed": {
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                    }
                },
                scopes=self.SCOPES,
            )
            self._credentials = flow.run_local_server(port=0)
        """
        logger.info("YouTube OAuth2 authentication (stub)")
        # TODO: Implement actual OAuth2 flow
        self._credentials = {"token": "placeholder"}

    def publish(self, content: dict[str, Any]) -> dict[str, Any]:
        """
        Upload a video to YouTube.

        Expected content keys:
            - title: Video title
            - body: Video description
            - media_path: Path to the video file
            - hashtags: List of hashtag strings (appended to description)
            - youtube_category_id: (optional) Category ID, default "22" (People & Blogs)
            - youtube_privacy: (optional) "public", "unlisted", or "private"

        Returns:
            Dict with video_id and url.
        """
        if not self._credentials:
            self.authenticate()

        video_metadata = {
            "snippet": {
                "title": content["title"],
                "description": self._build_description(content),
                "tags": [h.lstrip("#") for h in content.get("hashtags", [])],
                "categoryId": content.get("youtube_category_id", "22"),
            },
            "status": {
                "privacyStatus": content.get("youtube_privacy", "private"),
            },
        }

        media_path = content.get("media_path")
        if not media_path:
            raise ValueError("media_path is required for YouTube upload")

        # Stub: In production, use googleapiclient to upload:
        #
        #   from googleapiclient.discovery import build
        #   from googleapiclient.http import MediaFileUpload
        #
        #   youtube = build("youtube", "v3", credentials=self._credentials)
        #   media = MediaFileUpload(media_path, chunksize=-1, resumable=True)
        #   request = youtube.videos().insert(
        #       part="snippet,status",
        #       body=video_metadata,
        #       media_body=media,
        #   )
        #   response = request.execute()
        #   video_id = response["id"]

        logger.info("YouTube upload (stub): title=%s, file=%s",
                     content["title"], media_path)

        # Placeholder response
        video_id = "PLACEHOLDER_VIDEO_ID"
        return {
            "video_id": video_id,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "platform": "youtube",
        }

    @staticmethod
    def _build_description(content: dict[str, Any]) -> str:
        """Build the video description with hashtags."""
        parts = [content.get("body", "")]
        if content.get("hashtags"):
            parts.append(" ".join(content["hashtags"]))
        return "\n\n".join(parts)
