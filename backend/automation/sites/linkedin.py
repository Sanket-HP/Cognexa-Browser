"""LinkedIn public-jobs search automation.

This uses the anonymous ``/jobs/search`` page which doesn't require login
for basic listing data. Authenticated scraping is intentionally out of
scope for the MVP.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import quote_plus

from backend.automation.engine import AutomationResult
from backend.automation.sites.base import BaseSiteHandler
from backend.parser import ParsedCommand

if TYPE_CHECKING:  # pragma: no cover
    from playwright.async_api import Page


class LinkedInHandler(BaseSiteHandler):
    """Search LinkedIn's public job listings."""

    name = "linkedin"
    HOME_URL = "https://www.linkedin.com/"

    async def execute(self, page: "Page", parsed: ParsedCommand) -> AutomationResult:
        if parsed.action == "open" or not parsed.query:
            await page.goto(self.HOME_URL, wait_until="domcontentloaded")
            return AutomationResult(
                status="success",
                action="open",
                site=self.name,
                query=parsed.query,
                url=page.url,
                message="Opened LinkedIn homepage.",
            )

        search_url = (
            "https://www.linkedin.com/jobs/search/?keywords="
            + quote_plus(parsed.query)
        )
        await page.goto(search_url, wait_until="domcontentloaded")

        items: list[dict[str, str]] = []
        try:
            cards = await page.query_selector_all(
                "ul.jobs-search__results-list li, div.base-card"
            )
            for card in cards[:15]:
                title_el = await card.query_selector(
                    "h3.base-search-card__title, h3.job-search-card__title"
                )
                company_el = await card.query_selector(
                    "h4.base-search-card__subtitle, h4.job-search-card__subtitle"
                )
                link_el = await card.query_selector("a.base-card__full-link, a")
                location_el = await card.query_selector(
                    "span.job-search-card__location"
                )
                if not title_el or not link_el:
                    continue
                title = (await title_el.inner_text()).strip()
                href = await link_el.get_attribute("href") or ""
                company = (
                    (await company_el.inner_text()).strip() if company_el else ""
                )
                location = (
                    (await location_el.inner_text()).strip() if location_el else ""
                )
                items.append(
                    {
                        "title": title,
                        "url": href,
                        "company": company,
                        "location": location,
                    }
                )
        except Exception:  # pragma: no cover - best effort scraping
            items = []

        return AutomationResult(
            status="success",
            action="search",
            site=self.name,
            query=parsed.query,
            url=page.url,
            message=f"Found {len(items)} LinkedIn jobs for '{parsed.query}'.",
            items=items[:10],
        )

    def dry_run(self, parsed: ParsedCommand) -> AutomationResult:
        q = parsed.query or ""
        url = (
            "https://www.linkedin.com/jobs/search/?keywords=" + quote_plus(q)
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
                f"[dry-run] Would search LinkedIn jobs for '{q}'."
                if q
                else "[dry-run] Would open LinkedIn homepage."
            ),
            items=[
                {
                    "title": f"Sample {q} role",
                    "url": url,
                    "company": "Example Co.",
                    "location": "Remote",
                }
            ]
            if q
            else [],
            dry_run=True,
        )
