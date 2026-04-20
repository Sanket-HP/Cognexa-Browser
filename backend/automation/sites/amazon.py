"""Amazon product search automation."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING
from urllib.parse import quote_plus

from backend.automation.engine import AutomationResult
from backend.automation.sites.base import BaseSiteHandler
from backend.parser import ParsedCommand

if TYPE_CHECKING:  # pragma: no cover
    from playwright.async_api import Page


def _amazon_base(locale: str = "in") -> str:
    return f"https://www.amazon.{locale}"


class AmazonHandler(BaseSiteHandler):
    """Search Amazon for products and extract basic listing info."""

    name = "amazon"

    async def execute(self, page: "Page", parsed: ParsedCommand) -> AutomationResult:
        base = _amazon_base()
        if parsed.action == "open" or not parsed.query:
            await page.goto(base, wait_until="domcontentloaded")
            return AutomationResult(
                status="success",
                action="open",
                site=self.name,
                query=parsed.query,
                url=page.url,
                message="Opened Amazon homepage.",
            )

        search_url = f"{base}/s?k={quote_plus(parsed.query)}"
        await page.goto(search_url, wait_until="domcontentloaded")

        items: list[dict[str, str | float | None]] = []
        try:
            cards = await page.query_selector_all(
                "div.s-result-item[data-component-type='s-search-result']"
            )
            for card in cards[:15]:
                title_el = await card.query_selector("h2 span")
                link_el = await card.query_selector("h2 a")
                price_whole_el = await card.query_selector("span.a-price-whole")
                if not title_el or not link_el:
                    continue
                title = (await title_el.inner_text()).strip()
                href = await link_el.get_attribute("href") or ""
                full_url = href if href.startswith("http") else base + href

                price_text = (
                    (await price_whole_el.inner_text()).strip()
                    if price_whole_el
                    else ""
                )
                price = _parse_price(price_text)

                if parsed.price_max is not None and price is not None and price > parsed.price_max:
                    continue
                if parsed.price_min is not None and price is not None and price < parsed.price_min:
                    continue

                items.append({"title": title, "url": full_url, "price": price})
        except Exception:  # pragma: no cover - best effort scraping
            items = []

        # Sort cheapest first so "find cheapest X" works nicely.
        items.sort(key=lambda x: (x.get("price") is None, x.get("price") or 0))

        return AutomationResult(
            status="success",
            action="search",
            site=self.name,
            query=parsed.query,
            url=page.url,
            message=f"Found {len(items)} Amazon results for '{parsed.query}'.",
            items=items[:10],
        )

    def dry_run(self, parsed: ParsedCommand) -> AutomationResult:
        base = _amazon_base()
        q = parsed.query or ""
        url = f"{base}/s?k={quote_plus(q)}" if q else base
        notes = []
        if parsed.price_max is not None:
            notes.append(f"under {parsed.price_max:.0f}")
        if parsed.price_min is not None:
            notes.append(f"over {parsed.price_min:.0f}")
        detail = f" {' and '.join(notes)}" if notes else ""
        return AutomationResult(
            status="success",
            action=parsed.action if parsed.action != "unknown" else "search",
            site=self.name,
            query=parsed.query,
            url=url,
            message=(
                f"[dry-run] Would search Amazon for '{q}'{detail}."
                if q
                else "[dry-run] Would open Amazon homepage."
            ),
            items=[
                {
                    "title": f"Sample Amazon result for '{q}'",
                    "url": url,
                    "price": None,
                }
            ]
            if q
            else [],
            dry_run=True,
        )


def _parse_price(text: str) -> float | None:
    if not text:
        return None
    cleaned = re.sub(r"[^0-9.]", "", text)
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:  # pragma: no cover
        return None
