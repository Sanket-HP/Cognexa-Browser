"""Per-site automation handlers for Cognexa Browser."""

from __future__ import annotations

from backend.automation.sites.amazon import AmazonHandler
from backend.automation.sites.base import BaseSiteHandler
from backend.automation.sites.google import GoogleHandler
from backend.automation.sites.linkedin import LinkedInHandler

SITE_HANDLERS: dict[str, BaseSiteHandler] = {
    "amazon": AmazonHandler(),
    "linkedin": LinkedInHandler(),
    "google": GoogleHandler(),
}

__all__ = [
    "SITE_HANDLERS",
    "BaseSiteHandler",
    "AmazonHandler",
    "LinkedInHandler",
    "GoogleHandler",
]
