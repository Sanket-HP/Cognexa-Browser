"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass
class Settings:
    """Runtime configuration for the Cognexa Browser backend."""

    app_name: str = "Cognexa Browser"
    debug: bool = os.getenv("COGNEXA_DEBUG", "true").lower() == "true"

    database_url: str = os.getenv(
        "COGNEXA_DATABASE_URL",
        f"sqlite+aiosqlite:///{BASE_DIR / 'cognexa.db'}",
    )

    # Playwright / automation
    headless: bool = os.getenv("COGNEXA_HEADLESS", "true").lower() == "true"
    automation_timeout_ms: int = int(os.getenv("COGNEXA_TIMEOUT_MS", "20000"))
    screenshots_dir: Path = BASE_DIR / "backend" / "uploads" / "screenshots"
    resumes_dir: Path = BASE_DIR / "backend" / "uploads" / "resumes"

    # Security / CORS
    allowed_origins: tuple[str, ...] = tuple(
        os.getenv("COGNEXA_ALLOWED_ORIGINS", "*").split(",")
    )

    def ensure_dirs(self) -> None:
        """Create filesystem directories required at runtime."""
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.resumes_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()
