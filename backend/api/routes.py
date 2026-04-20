"""HTTP routes exposing the command executor, profile, and logs."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas import (
    AutomationResultOut,
    CommandRequest,
    CommandResponse,
    ExecutionLogOut,
    ParsedCommandOut,
    UserProfileIn,
    UserProfileOut,
)
from backend.automation import AutomationEngine
from backend.config import settings
from backend.database import ExecutionLog, UserProfile, get_session
from backend.parser import parse_command

router = APIRouter(prefix="/api", tags=["cognexa"])
engine = AutomationEngine()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}


@router.post("/commands", response_model=CommandResponse)
async def execute_command(
    payload: CommandRequest,
    session: AsyncSession = Depends(get_session),
) -> CommandResponse:
    """Parse a user command, run the automation, persist a log entry."""
    parsed = parse_command(payload.command)
    result = await engine.run(parsed)

    log = ExecutionLog(
        user_id=payload.user_id,
        command=payload.command,
        action=parsed.action,
        site=parsed.site,
        query=parsed.query,
        status=result.status,
        message=result.message,
        result_json=json.dumps(result.to_dict()),
        screenshot_path=result.screenshot_path,
    )
    session.add(log)
    await session.commit()
    await session.refresh(log)

    return CommandResponse(
        log_id=log.id,
        parsed=ParsedCommandOut(**parsed.to_dict()),
        result=AutomationResultOut(**result.to_dict()),
    )


@router.get("/logs", response_model=list[ExecutionLogOut])
async def list_logs(
    limit: int = 25,
    session: AsyncSession = Depends(get_session),
) -> list[ExecutionLog]:
    stmt = select(ExecutionLog).order_by(desc(ExecutionLog.created_at)).limit(limit)
    rows = (await session.execute(stmt)).scalars().all()
    return list(rows)


@router.post("/profiles", response_model=UserProfileOut, status_code=status.HTTP_201_CREATED)
async def create_profile(
    payload: UserProfileIn,
    session: AsyncSession = Depends(get_session),
) -> UserProfile:
    existing = (
        await session.execute(
            select(UserProfile).where(UserProfile.email == payload.email)
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A profile with email '{payload.email}' already exists.",
        )
    profile = UserProfile(
        name=payload.name, email=payload.email, phone=payload.phone
    )
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


@router.get("/profiles", response_model=list[UserProfileOut])
async def list_profiles(
    session: AsyncSession = Depends(get_session),
) -> list[UserProfile]:
    rows = (
        await session.execute(
            select(UserProfile).order_by(desc(UserProfile.created_at))
        )
    ).scalars().all()
    return list(rows)


@router.get("/profiles/{profile_id}", response_model=UserProfileOut)
async def get_profile(
    profile_id: int, session: AsyncSession = Depends(get_session)
) -> UserProfile:
    profile = await session.get(UserProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return profile


@router.post("/profiles/{profile_id}/resume", response_model=UserProfileOut)
async def upload_resume(
    profile_id: int,
    file: UploadFile,
    session: AsyncSession = Depends(get_session),
) -> UserProfile:
    profile = await session.get(UserProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    suffix = Path(file.filename or "resume").suffix or ".pdf"
    out_name = f"{profile_id}-{uuid.uuid4().hex[:8]}{suffix}"
    out_path = settings.resumes_dir / out_name
    content = await file.read()
    out_path.write_bytes(content)

    profile.resume_path = f"/uploads/resumes/{out_name}"
    await session.commit()
    await session.refresh(profile)
    return profile


@router.get("/parse")
async def parse_only(command: str) -> JSONResponse:
    """Utility endpoint that returns only the parser output (no browsing)."""
    parsed = parse_command(command)
    return JSONResponse(parsed.to_dict())
