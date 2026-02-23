from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, col
import json
import csv
from io import StringIO
from fastapi import Response

from app.api import deps
from app.core.database import get_session
from app.models.user import User
from app.models.scan_history import ScanHistory, ScanHistoryCreate, ScanHistoryRead
from app.models.organization import OrgMembership

import structlog

router = APIRouter()
logger = structlog.get_logger()


@router.get("/history", response_model=List[ScanHistoryRead])
async def get_scan_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    scan_type: str = Query(None, description="Filter by 'url' or 'file'"),
    organization_id: int = Query(None, description="Filter by organization"),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get scan history, optionally filtered by organization.
    """
    query = select(ScanHistory)

    if organization_id:
        # Verify user is in org
        mem_q = select(OrgMembership).where(
            OrgMembership.user_id == current_user.id,
            OrgMembership.organization_id == organization_id
        )
        mem_res = await session.exec(mem_q)
        if not mem_res.first():
            raise HTTPException(status_code=403, detail="Not a member of this organization")
        
        query = query.where(ScanHistory.organization_id == organization_id)
    else:
        query = query.where(
            ScanHistory.user_id == current_user.id,
            ScanHistory.organization_id == None
        )

    if scan_type:
        query = query.where(ScanHistory.scan_type == scan_type)

    query = query.order_by(col(ScanHistory.created_at).desc()).offset(skip).limit(limit)
    result = await session.exec(query)
    return result.all()


@router.post("/history", response_model=ScanHistoryRead, status_code=201)
async def save_scan_history(
    entry: ScanHistoryCreate,
    organization_id: int = Query(None, description="Organization to link to"),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Save a scan result to the history, optionally linked to an org.
    """
    if organization_id:
        mem_q = select(OrgMembership).where(
            OrgMembership.user_id == current_user.id,
            OrgMembership.organization_id == organization_id
        )
        mem_res = await session.exec(mem_q)
        if not mem_res.first():
            raise HTTPException(status_code=403, detail="Not a member of this organization")

    scan = ScanHistory(
        user_id=current_user.id,
        organization_id=organization_id,
        scan_type=entry.scan_type,
        target=entry.target,
        risk_score=entry.risk_score,
        risk_level=entry.risk_level,
        result_json=entry.result_json,
    )
    session.add(scan)
    await session.commit()
    await session.refresh(scan)
    logger.info("scan_history_saved", user_id=current_user.id, org_id=organization_id, scan_type=entry.scan_type)
    return scan


@router.delete("/history/{scan_id}", status_code=204)
async def delete_scan_history(
    scan_id: int,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(deps.get_current_user),
) -> None:
    """
    Delete a specific scan history entry (owner or org admin only).
    """
    scan = await session.get(ScanHistory, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    if scan.organization_id:
        mem_q = select(OrgMembership).where(
            OrgMembership.user_id == current_user.id,
            OrgMembership.organization_id == scan.organization_id,
            OrgMembership.role == "admin"
        )
        mem_res = await session.exec(mem_q)
        if not mem_res.first():
            raise HTTPException(status_code=403, detail="Only org admins can delete org scans")
    elif scan.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Scan not found")
        
    await session.delete(scan)
    await session.commit()


@router.get("/history/{scan_id}/export")
async def export_scan_history(
    scan_id: int,
    format: str = Query("json", description="Export format: 'json' or 'csv'"),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(deps.get_current_user),
) -> Response:
    """
    Export a specific scan history entry as JSON or CSV.
    """
    scan = await session.get(ScanHistory, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    if scan.organization_id:
        mem_q = select(OrgMembership).where(
            OrgMembership.user_id == current_user.id,
            OrgMembership.organization_id == scan.organization_id
        )
        mem_res = await session.exec(mem_q)
        if not mem_res.first():
            raise HTTPException(status_code=404, detail="Scan not found")
    elif scan.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Scan not found")
        
    try:
        data = json.loads(scan.result_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid scan data format")
        
    # Create valid filename
    target_clean = "".join([c if c.isalnum() else "_" for c in scan.target])
    filename = f"scan_{scan_id}_{target_clean}_{scan.created_at.strftime('%Y%m%d')}"
    
    if format.lower() == "json":
        return Response(
            content=json.dumps(data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename={filename}.json"}
        )
    elif format.lower() == "csv":
        output = StringIO()
        writer = csv.writer(output)
        
        # Flatten dictionary to 2 columns (Key, Value) to handle both URL and File scans
        writer.writerow(["Key", "Value"])
        
        def flatten_json(y):
            out = {}
            def flatten(x, name=''):
                if type(x) is dict:
                    for a in x:
                        flatten(x[a], name + a + '_')
                elif type(x) is list:
                    i = 0
                    for a in x:
                        flatten(a, name + str(i) + '_')
                        i += 1
                else:
                    out[name[:-1]] = x
            flatten(y)
            return out
            
        flat_data = flatten_json(data)
        for k, v in flat_data.items():
            writer.writerow([k, v])
            
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}.csv"}
        )
    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Use 'json' or 'csv'.")
