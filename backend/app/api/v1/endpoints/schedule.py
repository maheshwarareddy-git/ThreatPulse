from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from app.api import deps
from app.core.database import get_session
from app.models.user import User
from app.models.schedule import Schedule, ScheduleCreate, ScheduleRead
from app.models.organization import OrgMembership

import structlog

router = APIRouter()
logger = structlog.get_logger()

@router.get("/schedule", response_model=List[ScheduleRead])
async def get_schedules(
    organization_id: int = Query(None, description="Filter by organization"),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get all active schedules, optionally filtered by organization.
    """
    query = select(Schedule)
    
    if organization_id:
        mem_q = select(OrgMembership).where(
            OrgMembership.user_id == current_user.id,
            OrgMembership.organization_id == organization_id
        )
        mem_res = await session.execute(mem_q)
        if not mem_res.scalars().first():
            raise HTTPException(status_code=403, detail="Not a member of this organization")
            
        query = query.where(Schedule.organization_id == organization_id)
    else:
        query = query.where(
            Schedule.user_id == current_user.id,
            Schedule.organization_id == None
        )
        
    result = await session.execute(query)
    return result.scalars().all()

@router.post("/schedule", response_model=ScheduleRead, status_code=201)
async def create_schedule(
    entry: ScheduleCreate,
    organization_id: int = Query(None, description="Organization to link to"),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Create a new automated scan schedule, optionally linked to an org.
    """
    if entry.scan_type not in ["url", "file"]:
        raise HTTPException(status_code=400, detail="Invalid scan_type. Must be 'url' or 'file'")
        
    if entry.frequency not in ["daily", "weekly", "monthly"]:
        raise HTTPException(status_code=400, detail="Invalid frequency. Must be 'daily', 'weekly', or 'monthly'")

    if organization_id:
        mem_q = select(OrgMembership).where(
            OrgMembership.user_id == current_user.id,
            OrgMembership.organization_id == organization_id
        )
        mem_res = await session.execute(mem_q)
        if not mem_res.scalars().first():
            raise HTTPException(status_code=403, detail="Not a member of this organization")

    # Check if a schedule already exists for this exact target to avoid spam
    statement = select(Schedule).where(
        Schedule.target == entry.target,
        Schedule.scan_type == entry.scan_type
    )
    if organization_id:
        statement = statement.where(Schedule.organization_id == organization_id)
    else:
        statement = statement.where(Schedule.user_id == current_user.id, Schedule.organization_id == None)
        
    result = await session.execute(statement)
    existing = result.scalars().first()
    if existing:
        raise HTTPException(status_code=400, detail="A schedule already exists for this target")

    sched = Schedule(
        user_id=current_user.id,
        organization_id=organization_id,
        scan_type=entry.scan_type,
        target=entry.target,
        frequency=entry.frequency,
    )
    session.add(sched)
    await session.commit()
    await session.refresh(sched)
    
    logger.info("schedule_created", user_id=current_user.id, org_id=organization_id, target=sched.target)
    return sched

@router.delete("/schedule/{schedule_id}", status_code=204)
async def delete_schedule(
    schedule_id: int,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(deps.get_current_user),
) -> None:
    """
    Delete a scheduled scan. Organzation admins can delete org schedules.
    """
    sched = await session.get(Schedule, schedule_id)
    if not sched:
        raise HTTPException(status_code=404, detail="Schedule not found")

    if sched.organization_id:
        mem_q = select(OrgMembership).where(
            OrgMembership.user_id == current_user.id,
            OrgMembership.organization_id == sched.organization_id,
            OrgMembership.role == "admin"
        )
        mem_res = await session.execute(mem_q)
        if not mem_res.scalars().first():
            raise HTTPException(status_code=403, detail="Only org admins can delete org schedules")
    elif sched.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Schedule not found")
        
    await session.delete(sched)
    await session.commit()
