"""Playwright-backed browser automation engine.

The engine owns a lazily-started Playwright browser and dispatches a
:class:`backend.parser.ParsedCommand` to the appropriate site handler
in :mod:`backend.automation.sites`.

If Playwright or system browser dependencies are unavailable the engine
falls back to a deterministic "dry-run" mode so the UI still gets a
useful, testable response. This keeps the MVP runnable on minimal
machines while preserving a real browsing path when Playwright is set up.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from backend.config import settings
from backend.parser import ParsedCommand

logger = logging.getLogger(__name__)


@dataclass
class AutomationResult:
    """Structured result of executing a :class:`ParsedCommand`."""

    status: str  # "success" | "error" | "skipped"
    action: str
    site: str | None
    query: str | None
    url: str | None = None
    message: str = ""
    items: list[dict[str, Any]] = field(default_factory=list)
    screenshot_path: str | None = None
    duration_ms: int = 0
    dry_run: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "action": self.action,
            "site": self.site,
            "query": self.query,
            "url": self.url,
            "message": self.message,
            "items": self.items,
            "screenshot_path": self.screenshot_path,
            "duration_ms": self.duration_ms,
            "dry_run": self.dry_run,
        }


class AutomationEngine:
    """Thin wrapper that delegates to per-site handlers via Playwright."""

    def __init__(self, headless: bool | None = None) -> None:
        self.headless = settings.headless if headless is None else headless
        self._lock = asyncio.Lock()

    async def run(self, parsed: ParsedCommand) -> AutomationResult:
        """Execute ``parsed`` and return an :class:`AutomationResult`."""
        from backend.automation.sites import SITE_HANDLERS

        started = time.perf_counter()

        if parsed.action == "unknown" or parsed.site is None:
            return AutomationResult(
                status="error",
                action=parsed.action,
                site=parsed.site,
                query=parsed.query,
                message=(
                    "I couldn't understand that command. Try e.g. "
                    "\"search headphones on amazon\" or "
                    "\"find data science internships on linkedin\"."
                ),
                duration_ms=int((time.perf_counter() - started) * 1000),
            )

        handler = SITE_HANDLERS.get(parsed.site)
        if handler is None:
            return AutomationResult(
                status="error",
                action=parsed.action,
                site=parsed.site,
                query=parsed.query,
                message=f"No automation handler is registered for '{parsed.site}'.",
                duration_ms=int((time.perf_counter() - started) * 1000),
            )

        async with self._lock:
            try:
                from playwright.async_api import async_playwright  # type: ignore
            except Exception as exc:  # pragma: no cover - import guard
                logger.warning("Playwright unavailable, running dry-run: %s", exc)
                result = handler.dry_run(parsed)
                result.duration_ms = int((time.perf_counter() - started) * 1000)
                result.dry_run = True
                return result

            try:
                async with async_playwright() as pw:
                    browser = await pw.chromium.launch(headless=self.headless)
                    context = await browser.new_context()
                    page = await context.new_page()
                    page.set_default_timeout(settings.automation_timeout_ms)

                    result = await handler.execute(page, parsed)

                    # Capture a screenshot for the execution log panel.
                    screenshot_name = f"{parsed.site}-{uuid.uuid4().hex[:8]}.png"
                    screenshot_path = settings.screenshots_dir / screenshot_name
                    try:
                        await page.screenshot(path=str(screenshot_path), full_page=False)
                        result.screenshot_path = _relative_upload(screenshot_path)
                    except Exception as screenshot_exc:  # pragma: no cover
                        logger.warning("Screenshot failed: %s", screenshot_exc)

                    await context.close()
                    await browser.close()
            except Exception as exc:
                logger.warning("Playwright run failed, returning dry-run: %s", exc)
                fallback = handler.dry_run(parsed)
                hint = (
                    "Run `python -m playwright install chromium` to enable live browsing."
                    if "Executable doesn't exist" in str(exc)
                    else f"{exc.__class__.__name__}: {exc}"
                )
                fallback.message = f"[dry-run] {fallback.message.removeprefix('[dry-run] ')} — {hint}"
                fallback.dry_run = True
                fallback.duration_ms = int((time.perf_counter() - started) * 1000)
                return fallback

        result.duration_ms = int((time.perf_counter() - started) * 1000)
        return result


def _relative_upload(path: Path) -> str:
    """Convert an absolute screenshot path to a URL served by FastAPI."""
    try:
        rel = path.relative_to(settings.screenshots_dir.parent)
        return f"/uploads/{rel.as_posix()}"
    except ValueError:
        return path.as_posix()
