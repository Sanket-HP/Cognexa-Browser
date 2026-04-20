"""Pydantic schemas for API request/response payloads."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CommandRequest(BaseModel):
    """Incoming natural-language command from the dashboard."""

    command: str = Field(..., min_length=1, max_length=1000)
    user_id: int | None = None


class ParsedCommandOut(BaseModel):
    action: str
    site: str | None
    query: str | None
    price_min: float | None = None
    price_max: float | None = None
    raw: str
    notes: list[str] = []


class AutomationResultOut(BaseModel):
    status: str
    action: str
    site: str | None
    query: str | None
    url: str | None
    message: str
    items: list[dict[str, Any]] = []
    screenshot_path: str | None = None
    duration_ms: int
    dry_run: bool = False


class CommandResponse(BaseModel):
    log_id: int
    parsed: ParsedCommandOut
    result: AutomationResultOut


class UserProfileIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    phone: str | None = Field(None, max_length=40)


class UserProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    phone: str | None
    resume_path: str | None
    created_at: datetime
    updated_at: datetime


class ExecutionLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    command: str
    action: str
    site: str | None
    query: str | None
    status: str
    message: str | None
    screenshot_path: str | None
    created_at: datetime
