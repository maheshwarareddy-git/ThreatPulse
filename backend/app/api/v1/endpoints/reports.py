from fastapi import APIRouter, HTTPException, Body
from fastapi.responses import StreamingResponse
from app.services.pdf_generator import pdf_service
from typing import Dict, Any
import structlog

router = APIRouter()
logger = structlog.get_logger()

@router.post("/reports/create")
async def create_report(payload: Dict[str, Any] = Body(...)):
    """
    Generates a PDF report for the given scan results.
    Payload: { "scan_type": "url"|"file", "data": {...}, "ai_summary": "..." }
    """
    scan_type = payload.get("scan_type")
    data = payload.get("data")
    
    # Merge AI summary if exists at top level into data for service to use
    if "ai_summary" in payload:
        data["ai_summary"] = payload["ai_summary"]

    if not scan_type or not data:
        raise HTTPException(status_code=400, detail="Missing scan_type or data")

    try:
        pdf_buffer = pdf_service.generate_scan_report(scan_type, data)
        
        headers = {
            'Content-Disposition': f'attachment; filename="ThreatPulse_Report_{scan_type}.pdf"'
        }
        
        return StreamingResponse(pdf_buffer, media_type="application/pdf", headers=headers)
    except Exception as e:
        logger.error("pdf_generation_failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to generate report")
