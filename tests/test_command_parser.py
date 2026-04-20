"""Unit tests for the rule-based command parser."""

from __future__ import annotations

from backend.parser import parse_command


def test_cheapest_laptop_under_price() -> None:
    parsed = parse_command("find cheapest laptop under 50000")
    assert parsed.action == "search"
    assert parsed.site == "amazon"
    assert parsed.query == "laptop"
    assert parsed.price_max == 50000.0


def test_linkedin_internships() -> None:
    parsed = parse_command("search data science internships on LinkedIn")
    assert parsed.action == "search"
    assert parsed.site == "linkedin"
    assert parsed.query is not None
    assert "data" in parsed.query and "science" in parsed.query


def test_open_amazon_and_search_headphones() -> None:
    parsed = parse_command("open Amazon and search headphones")
    assert parsed.action == "search"
    assert parsed.site == "amazon"
    assert parsed.query == "headphones"


def test_google_default_when_ambiguous() -> None:
    parsed = parse_command("search best python web frameworks")
    assert parsed.action == "search"
    assert parsed.site == "google"
    assert parsed.query is not None
    assert "python" in parsed.query


def test_open_site_only() -> None:
    parsed = parse_command("open linkedin")
    assert parsed.action == "open"
    assert parsed.site == "linkedin"
    assert parsed.query is None


def test_unknown_command_is_graceful() -> None:
    parsed = parse_command("hello there")
    assert parsed.action == "unknown"


def test_price_over_filter() -> None:
    parsed = parse_command("find headphones over 2000 on amazon")
    assert parsed.site == "amazon"
    assert parsed.price_min == 2000.0
    assert parsed.query == "headphones"


def test_empty_input() -> None:
    parsed = parse_command("")
    assert parsed.action == "unknown"
    assert parsed.site is None
