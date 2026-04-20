"""Browser automation engine built on Playwright."""

from backend.automation.engine import AutomationEngine, AutomationResult
from backend.automation.sites import SITE_HANDLERS

__all__ = ["AutomationEngine", "AutomationResult", "SITE_HANDLERS"]
