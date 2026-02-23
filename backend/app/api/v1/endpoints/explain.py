from fastapi import APIRouter, HTTPException, Body
from app.services.ai_service import ai_service
from typing import Dict, Any
import structlog

router = APIRouter()
logger = structlog.get_logger()

@router.post("/explain")
async def explain_endpoint(payload: Dict[str, Any] = Body(...)):
    """
    Generates an AI explanation for the provided scan results.
    Payload must contain 'scan_type' ('url' or 'file') and 'data' (the results).
    """
    scan_type = payload.get("scan_type")
    data = payload.get("data")
    
    if not scan_type or not data:
        raise HTTPException(status_code=400, detail="Missing scan_type or data")
        
    explanation = await ai_service.explain_scan_results(scan_type, data)
    
    return {"explanation": explanation}
