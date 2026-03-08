"""
Quality Gate

Validates content against platform-specific rules before publishing.
Returns a GO / NO-GO decision with detailed issue reporting.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "platforms.json"


class QualityGate:
    """
    Checks content against platform rules defined in platforms.json.

    Checks performed:
      - Caption length per platform
      - Required hashtag count
      - Image dimension requirements
      - Content policy keywords
    """

    def __init__(self, config_path: str | Path | None = None) -> None:
        config_file = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
        self._rules = self._load_rules(config_file)

    @staticmethod
    def _load_rules(config_path: Path) -> dict[str, Any]:
        """Load platform rules from JSON config."""
        if not config_path.exists():
            logger.warning("Config not found at %s; using empty rules", config_path)
            return {}
        with open(config_path) as f:
            return json.load(f)

    def check(self, content: dict[str, Any]) -> dict[str, Any]:
        """
        Run all quality checks on the content.

        Args:
            content: The processed content dict.

        Returns:
            {
                "passed": bool,
                "decision": "GO" or "NO-GO",
                "issues": list of issue strings,
                "warnings": list of warning strings,
                "checks": dict of individual check results,
            }
        """
        issues: list[str] = []
        warnings: list[str] = []
        checks: dict[str, Any] = {}

        platforms = content.get("platforms", [])
        captions = content.get("captions", {})

        for platform in platforms:
            platform_rules = self._rules.get(platform, {})
            if not platform_rules:
                warnings.append(f"No rules defined for platform '{platform}'")
                continue

            # Caption length check
            caption = captions.get(platform, content.get("body", ""))
            caption_result = self._check_caption_length(
                caption, platform, platform_rules
            )
            checks[f"{platform}_caption_length"] = caption_result
            if not caption_result["ok"]:
                issues.append(caption_result["message"])

            # Hashtag check
            hashtag_result = self._check_hashtags(
                content.get("hashtags", []), platform, platform_rules
            )
            checks[f"{platform}_hashtags"] = hashtag_result
            if not hashtag_result["ok"]:
                if hashtag_result.get("severity") == "warning":
                    warnings.append(hashtag_result["message"])
                else:
                    issues.append(hashtag_result["message"])

            # Image dimensions check
            if content.get("media_dimensions"):
                dims_result = self._check_image_dimensions(
                    content["media_dimensions"], platform, platform_rules
                )
                checks[f"{platform}_image_dimensions"] = dims_result
                if not dims_result["ok"]:
                    issues.append(dims_result["message"])

        # Content policy check (platform-independent)
        policy_result = self._check_content_policy(content)
        checks["content_policy"] = policy_result
        if not policy_result["ok"]:
            issues.append(policy_result["message"])

        passed = len(issues) == 0
        return {
            "passed": passed,
            "decision": "GO" if passed else "NO-GO",
            "issues": issues,
            "warnings": warnings,
            "checks": checks,
        }

    @staticmethod
    def _check_caption_length(
        caption: str, platform: str, rules: dict[str, Any]
    ) -> dict[str, Any]:
        """Check if caption length is within platform limits."""
        max_length = rules.get("max_caption_length")
        if max_length is None:
            return {"ok": True, "message": "No caption length limit defined"}

        actual = len(caption)
        if actual > max_length:
            return {
                "ok": False,
                "message": (
                    f"[{platform}] Caption too long: {actual}/{max_length} chars"
                ),
                "actual": actual,
                "limit": max_length,
            }

        return {
            "ok": True,
            "message": f"[{platform}] Caption length OK: {actual}/{max_length}",
            "actual": actual,
            "limit": max_length,
        }

    @staticmethod
    def _check_hashtags(
        hashtags: list[str], platform: str, rules: dict[str, Any]
    ) -> dict[str, Any]:
        """Check hashtag count against platform limits."""
        max_hashtags = rules.get("max_hashtags")
        min_hashtags = rules.get("min_hashtags", 0)

        count = len(hashtags)

        if max_hashtags is not None and count > max_hashtags:
            return {
                "ok": False,
                "message": (
                    f"[{platform}] Too many hashtags: {count}/{max_hashtags}"
                ),
                "count": count,
                "limit": max_hashtags,
            }

        if count < min_hashtags:
            return {
                "ok": False,
                "severity": "warning",
                "message": (
                    f"[{platform}] Too few hashtags: {count}/{min_hashtags} minimum"
                ),
                "count": count,
                "minimum": min_hashtags,
            }

        return {"ok": True, "message": f"[{platform}] Hashtags OK: {count}"}

    @staticmethod
    def _check_image_dimensions(
        dimensions: dict[str, int], platform: str, rules: dict[str, Any]
    ) -> dict[str, Any]:
        """Check image dimensions against platform requirements."""
        image_rules = rules.get("image", {})
        min_width = image_rules.get("min_width", 0)
        min_height = image_rules.get("min_height", 0)
        aspect_ratios = image_rules.get("aspect_ratios", [])

        width = dimensions.get("width", 0)
        height = dimensions.get("height", 0)

        if width < min_width or height < min_height:
            return {
                "ok": False,
                "message": (
                    f"[{platform}] Image too small: {width}x{height}, "
                    f"minimum {min_width}x{min_height}"
                ),
            }

        if aspect_ratios and height > 0:
            ratio = round(width / height, 2)
            valid_ratios = [eval(r) if isinstance(r, str) else r for r in aspect_ratios]
            tolerance = 0.05
            if not any(abs(ratio - vr) < tolerance for vr in valid_ratios):
                return {
                    "ok": False,
                    "message": (
                        f"[{platform}] Invalid aspect ratio: {ratio}, "
                        f"expected one of {aspect_ratios}"
                    ),
                }

        return {"ok": True, "message": f"[{platform}] Image dimensions OK"}

    @staticmethod
    def _check_content_policy(content: dict[str, Any]) -> dict[str, Any]:
        """
        Basic content policy check.

        This is a placeholder for more sophisticated content moderation.
        In production, integrate with a content moderation API.
        """
        # Example: check for placeholder/test content
        title = content.get("title", "").lower()
        body = content.get("body", "").lower()
        text = f"{title} {body}"

        # Flag obviously incomplete content
        incomplete_markers = ["todo", "placeholder", "lorem ipsum", "test post"]
        found = [m for m in incomplete_markers if m in text]

        if found:
            return {
                "ok": False,
                "message": (
                    f"Content appears incomplete (found: {', '.join(found)}). "
                    "Remove placeholder text before publishing."
                ),
            }

        return {"ok": True, "message": "Content policy check passed"}
