"""Rule-based natural-language command parser.

Converts free-form user instructions such as::

    "find cheapest laptop under 50000"
    "search data science internships on LinkedIn"
    "open Amazon and search headphones"
    "google best python frameworks"

into a :class:`ParsedCommand` describing which site to drive and what
query / filters to apply. The parser is deliberately rule-based so the
MVP has zero external model dependencies but remains easy to extend.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any


SUPPORTED_SITES: dict[str, tuple[str, ...]] = {
    "amazon": ("amazon", "amzn"),
    "linkedin": ("linkedin", "linked in"),
    "google": ("google", "goog"),
}

# Words that signal what the user wants to do.
SEARCH_VERBS = (
    "search",
    "find",
    "look for",
    "look up",
    "lookup",
    "show",
    "get",
    "buy",
    "shop",
    "google",
)
OPEN_VERBS = ("open", "visit", "go to", "navigate to", "launch")

# Tokens we want to strip before extracting the product/job query.
FILLER_WORDS = {
    "the",
    "a",
    "an",
    "some",
    "please",
    "me",
    "for",
    "on",
    "in",
    "at",
    "and",
    "then",
    "to",
}

# Category hints used to disambiguate when a site isn't explicitly named.
LINKEDIN_HINTS = ("internship", "internships", "job", "jobs", "career", "careers")
AMAZON_HINTS = (
    "buy",
    "price",
    "cheapest",
    "cheap",
    "deal",
    "deals",
    "product",
    "laptop",
    "headphone",
    "headphones",
    "phone",
    "mobile",
    "book",
    "books",
)


@dataclass
class ParsedCommand:
    """Structured representation of a user's natural-language command."""

    action: str  # "search" | "open" | "unknown"
    site: str | None = None  # "amazon" | "linkedin" | "google" | None
    query: str | None = None
    price_max: float | None = None
    price_min: float | None = None
    raw: str = ""
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _detect_site(text: str) -> str | None:
    for canonical, aliases in SUPPORTED_SITES.items():
        for alias in aliases:
            if re.search(rf"\b{re.escape(alias)}\b", text):
                return canonical
    return None


def _detect_action(text: str) -> str:
    for verb in OPEN_VERBS:
        if re.search(rf"\b{re.escape(verb)}\b", text):
            # "open amazon and search x" should still be a search action if a
            # search verb follows. Handled by caller giving preference to
            # search when both are present.
            if any(re.search(rf"\b{re.escape(v)}\b", text) for v in SEARCH_VERBS):
                return "search"
            return "open"
    for verb in SEARCH_VERBS:
        if re.search(rf"\b{re.escape(verb)}\b", text):
            return "search"
    return "unknown"


def _extract_price_filters(text: str) -> tuple[float | None, float | None, str]:
    """Return (price_min, price_max, text_without_price_clauses)."""
    price_max: float | None = None
    price_min: float | None = None

    patterns_max = [
        r"under\s+(?:rs\.?|inr|\$|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)(?:\s*k)?",
        r"below\s+(?:rs\.?|inr|\$|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)(?:\s*k)?",
        r"less than\s+(?:rs\.?|inr|\$|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)(?:\s*k)?",
    ]
    patterns_min = [
        r"over\s+(?:rs\.?|inr|\$|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)(?:\s*k)?",
        r"above\s+(?:rs\.?|inr|\$|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)(?:\s*k)?",
        r"more than\s+(?:rs\.?|inr|\$|₹)?\s*([0-9][0-9,]*(?:\.[0-9]+)?)(?:\s*k)?",
    ]

    def _parse(match: re.Match[str]) -> float:
        raw = match.group(1).replace(",", "")
        value = float(raw)
        if match.group(0).rstrip().lower().endswith("k"):
            value *= 1000
        return value

    cleaned = text
    for pat in patterns_max:
        m = re.search(pat, cleaned)
        if m:
            price_max = _parse(m)
            cleaned = (cleaned[: m.start()] + cleaned[m.end() :]).strip()
            break
    for pat in patterns_min:
        m = re.search(pat, cleaned)
        if m:
            price_min = _parse(m)
            cleaned = (cleaned[: m.start()] + cleaned[m.end() :]).strip()
            break
    return price_min, price_max, cleaned


def _clean_query(text: str, site: str | None) -> str:
    """Remove verbs, site names, and filler words to isolate the query."""
    remove_tokens: list[str] = []
    remove_tokens.extend(SEARCH_VERBS)
    remove_tokens.extend(OPEN_VERBS)
    if site:
        remove_tokens.extend(SUPPORTED_SITES[site])
    remove_tokens.extend(["cheapest", "cheap", "best"])

    cleaned = text
    for token in remove_tokens:
        cleaned = re.sub(rf"\b{re.escape(token)}\b", " ", cleaned)

    tokens = [t for t in re.split(r"\s+", cleaned) if t and t not in FILLER_WORDS]
    return " ".join(tokens).strip()


def parse_command(raw_command: str) -> ParsedCommand:
    """Parse ``raw_command`` into a structured :class:`ParsedCommand`."""
    if not raw_command or not raw_command.strip():
        return ParsedCommand(action="unknown", raw=raw_command or "")

    original = raw_command.strip()
    text = original.lower()

    site = _detect_site(text)
    action = _detect_action(text)
    price_min, price_max, text_wo_price = _extract_price_filters(text)
    query = _clean_query(text_wo_price, site)

    # If no site was named but the query hints at a category, pick a default.
    if site is None:
        if any(h in text for h in LINKEDIN_HINTS):
            site = "linkedin"
        elif any(h in text for h in AMAZON_HINTS) or price_max is not None:
            site = "amazon"
        elif action == "search":
            site = "google"

    # "open <site>" with no trailing query should stay action=open.
    if action == "open" and not query and site is not None:
        return ParsedCommand(
            action="open",
            site=site,
            query=None,
            price_min=price_min,
            price_max=price_max,
            raw=original,
        )

    # "google best python frameworks" — the verb "google" also names the site
    # and should not be dropped from intent detection.
    if action == "unknown" and site is not None and query:
        action = "search"

    if action == "unknown":
        return ParsedCommand(
            action="unknown",
            site=site,
            query=query or None,
            raw=original,
            notes=["Could not detect a supported action."],
        )

    return ParsedCommand(
        action=action,
        site=site,
        query=query or None,
        price_min=price_min,
        price_max=price_max,
        raw=original,
    )
