"""
Publisher modules for various social media platforms.

Each publisher implements the BasePublisher interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BasePublisher(ABC):
    """Base class for platform publishers."""

    @abstractmethod
    def publish(self, content: dict[str, Any]) -> dict[str, Any]:
        """
        Publish content to the platform.

        Args:
            content: The processed content dict from the pipeline.

        Returns:
            A dict with publication metadata (e.g., post_id, url).
        """
        ...

    @abstractmethod
    def validate_credentials(self) -> bool:
        """Check that API credentials are configured and valid."""
        ...
