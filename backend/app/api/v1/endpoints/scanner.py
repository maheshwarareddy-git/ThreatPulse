from fastapi import APIRouter, HTTPException
from app.schemas.scan import URLScanRequest, URLScanResponse
from app.services.url_scanner import perform_full_scan
import structlog

router = APIRouter()
logger = structlog.get_logger()

@router.post("/scan/url", response_model=URLScanResponse)
async def scan_url_endpoint(request: URLScanRequest):
    """
    Initiates a full security scan for the provided URL.
    Checks SSL, Headers, Ports, and more.
    """
    try:
        result = await perform_full_scan(request)
        return result
    except Exception as e:
        logger.error("scan_endpoint_error", error=str(e))
        raise HTTPException(status_code=500, detail="Scan failed due to internal error")
