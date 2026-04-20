"""Shared base class for site-specific automation handlers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from backend.parser import ParsedCommand

if TYPE_CHECKING:  # pragma: no cover
    from playwright.async_api import Page

    from backend.automation.engine import AutomationResult


class BaseSiteHandler(ABC):
    """Abstract base class implemented by every supported site."""

    #: Canonical site identifier (must match keys in ``SITE_HANDLERS``).
    name: str = ""

    @abstractmethod
    async def execute(self, page: "Page", parsed: ParsedCommand) -> "AutomationResult":
        """Drive the browser for ``parsed`` and return a structured result."""

    @abstractmethod
    def dry_run(self, parsed: ParsedCommand) -> "AutomationResult":
        """Return a deterministic preview result without launching a browser."""
