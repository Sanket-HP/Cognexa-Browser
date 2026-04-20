"""Google search automation."""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import quote_plus

from backend.automation.engine import AutomationResult
from backend.automation.sites.base import BaseSiteHandler
from backend.parser import ParsedCommand

if TYPE_CHECKING:  # pragma: no cover
    from playwright.async_api import Page


class GoogleHandler(BaseSiteHandler):
    """Google search handler (``action=search`` or ``action=open``)."""

    name = "google"
    HOME_URL = "https://www.google.com/"

    async def execute(self, page: "Page", parsed: ParsedCommand) -> AutomationResult:
        if parsed.action == "open" or not parsed.query:
            await page.goto(self.HOME_URL, wait_until="domcontentloaded")
            return AutomationResult(
                status="success",
                action="open",
                site=self.name,
                query=parsed.query,
                url=page.url,
                message="Opened Google homepage.",
            )

        search_url = (
            f"https://www.google.com/search?q={quote_plus(parsed.query)}&hl=en"
        )
        await page.goto(search_url, wait_until="domcontentloaded")

        items: list[dict[str, str]] = []
        try:
            nodes = await page.query_selector_all("div.g, div.MjjYud")
            for node in nodes[:10]:
                title_el = await node.query_selector("h3")
                link_el = await node.query_selector("a")
                snippet_el = await node.query_selector(
                    "div[data-sncf], div.VwiC3b, span.aCOpRe"
                )
                if not title_el or not link_el:
                    continue
                title = (await title_el.inner_text()).strip()
                href = await link_el.get_attribute("href")
                snippet = (
                    (await snippet_el.inner_text()).strip() if snippet_el else ""
                )
                if title and href:
                    items.append({"title": title, "url": href, "snippet": snippet})
        except Exception:  # pragma: no cover - best effort scraping
            items = []

        return AutomationResult(
            status="success",
            action="search",
            site=self.name,
            query=parsed.query,
            url=page.url,
            message=f"Found {len(items)} Google results for '{parsed.query}'.",
            items=items,
        )

    def dry_run(self, parsed: ParsedCommand) -> AutomationResult:
        q = parsed.query or ""
        url = (
            f"https://www.google.com/search?q={quote_plus(q)}"
            if q
            else self.HOME_URL
        )
        return AutomationResult(
            status="success",
            action=parsed.action if parsed.action != "unknown" else "search",
            site=self.name,
            query=parsed.query,
            url=url,
            message=(
                f"[dry-run] Would run Google search for '{q}'."
                if q
                else "[dry-run] Would open Google homepage."
            ),
            items=[
                {
                    "title": f"Top result for '{q}'",
                    "url": url,
                    "snippet": "Dry-run placeholder — run Playwright to fetch real results.",
                }
            ]
            if q
            else [],
            dry_run=True,
        )
