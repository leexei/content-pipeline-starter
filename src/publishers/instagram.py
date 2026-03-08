"""
Instagram Publisher

Publishes content via the Instagram Graph API (for Business/Creator accounts).

Setup:
  1. Create a Facebook App at developers.facebook.com.
  2. Add Instagram Graph API permissions.
  3. Generate a long-lived access token.
  4. Set INSTAGRAM_ACCESS_TOKEN and INSTAGRAM_BUSINESS_ACCOUNT_ID env vars.

Reference:
  https://developers.facebook.com/docs/instagram-api/guides/content-publishing
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

from src.publishers import BasePublisher

logger = logging.getLogger(__name__)


class InstagramPublisher(BasePublisher):
    """Publisher for Instagram using the Graph API."""

    BASE_URL = "https://graph.facebook.com/v18.0"

    def __init__(self) -> None:
        self.access_token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
        self.account_id = os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")

    def validate_credentials(self) -> bool:
        """Check that API credentials are configured."""
        if not self.access_token:
            logger.error("INSTAGRAM_ACCESS_TOKEN not set")
            return False
        if not self.account_id:
            logger.error("INSTAGRAM_BUSINESS_ACCOUNT_ID not set")
            return False
        return True

    def publish(self, content: dict[str, Any]) -> dict[str, Any]:
        """
        Publish an image post to Instagram.

        The Instagram Graph API uses a two-step process:
          1. Create a media container (upload the image).
          2. Publish the container.

        Expected content keys:
            - captions.instagram: Caption text (built by the pipeline)
            - media_url: Public URL of the image (Instagram requires a URL, not a file)

        Returns:
            Dict with post_id and platform.
        """
        caption = content.get("captions", {}).get("instagram", content.get("body", ""))
        media_url = content.get("media_url")

        if not media_url:
            raise ValueError(
                "media_url (public URL) is required for Instagram. "
                "Instagram Graph API does not accept local file uploads."
            )

        # Step 1: Create media container
        container_id = self._create_container(media_url, caption)

        # Step 2: Wait for container to be ready (Instagram processes async)
        self._wait_for_container(container_id)

        # Step 3: Publish the container
        post_id = self._publish_container(container_id)

        return {
            "post_id": post_id,
            "platform": "instagram",
        }

    def _create_container(self, image_url: str, caption: str) -> str:
        """
        Create a media container for a single image post.

        In production:
            import requests

            response = requests.post(
                f"{self.BASE_URL}/{self.account_id}/media",
                params={
                    "image_url": image_url,
                    "caption": caption,
                    "access_token": self.access_token,
                },
            )
            response.raise_for_status()
            return response.json()["id"]
        """
        logger.info("Instagram container creation (stub): image=%s", image_url)
        return "PLACEHOLDER_CONTAINER_ID"

    def _wait_for_container(
        self, container_id: str, max_attempts: int = 10, interval: float = 5.0
    ) -> None:
        """
        Poll the container status until it's ready for publishing.

        In production:
            for attempt in range(max_attempts):
                response = requests.get(
                    f"{self.BASE_URL}/{container_id}",
                    params={
                        "fields": "status_code",
                        "access_token": self.access_token,
                    },
                )
                status = response.json().get("status_code")
                if status == "FINISHED":
                    return
                elif status == "ERROR":
                    raise RuntimeError("Container processing failed")
                time.sleep(interval)
        """
        logger.info("Waiting for container %s (stub)", container_id)

    def _publish_container(self, container_id: str) -> str:
        """
        Publish a ready media container.

        In production:
            response = requests.post(
                f"{self.BASE_URL}/{self.account_id}/media_publish",
                params={
                    "creation_id": container_id,
                    "access_token": self.access_token,
                },
            )
            response.raise_for_status()
            return response.json()["id"]
        """
        logger.info("Instagram publish (stub): container=%s", container_id)
        return "PLACEHOLDER_POST_ID"
