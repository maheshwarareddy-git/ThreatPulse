import asyncio
from datetime import datetime
import structlog
from app.schemas.scan import URLScanRequest, URLScanResponse, WhoisData
import aiohttp
from urllib.parse import urlparse
from app.core.config import settings

# Import individual services
from app.services.ssl_checker import check_ssl
from app.services.header_checker import check_headers
from app.services.port_scanner import scan_ports

logger = structlog.get_logger()

# Placeholder for WHOIS until library integration details are finalized for async use
# python-whois is blocking, so we'd wrap it in to_thread like SSL
async def check_whois(url: str) -> WhoisData:
    # Dummy implementation for now, or wrap synchronous calling later
    return WhoisData(registrar="Unknown", creation_date=None, country="Unknown", isp="Unknown")

async def check_domain_blacklist(url: str) -> dict:
    if not settings.VIRUSTOTAL_API_KEY:
        return {"error": "API key not configured", "status": "skipped"}
    
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.split(':')[0]
        if not domain:
            domain = parsed.path.split('/')[0]

        headers = {"x-apikey": settings.VIRUSTOTAL_API_KEY}
        api_url = f"https://www.virustotal.com/api/v3/domains/{domain}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(api_url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    stats = data["data"]["attributes"]["last_analysis_stats"]
                    return {
                        "malicious": stats.get("malicious", 0),
                        "suspicious": stats.get("suspicious", 0),
                        "harmless": stats.get("harmless", 0),
                        "undetected": stats.get("undetected", 0)
                    }
                elif response.status == 404:
                    return {"status": "clean", "message": "Domain not found in VT database"}
                else:
                    return {"error": f"API Error: {response.status}"}
    except Exception as e:
        logger.error("vt_domain_request_failed", error=str(e))
        return {"error": str(e)}

async def perform_full_scan(request: URLScanRequest) -> URLScanResponse:
    url_str = str(request.url)
    logger.info("starting_url_scan", target=url_str)
    
    # Run all scanners in parallel
    ssl_task = asyncio.create_task(check_ssl(url_str))
    headers_task = asyncio.create_task(check_headers(url_str))
    ports_task = asyncio.create_task(scan_ports(url_str))
    whois_task = asyncio.create_task(check_whois(url_str))
    blacklist_task = asyncio.create_task(check_domain_blacklist(url_str))
    
    ssl_res, headers_res, ports_res, whois_res, blacklist_res = await asyncio.gather(
        ssl_task, headers_task, ports_task, whois_task, blacklist_task
    )
    
    # Calculate Risk Score (0-100)
    score = 0
    
    # Weights
    if not ssl_res.valid:
        score += 40
    elif ssl_res.days_remaining < 30:
        score += 15
        
    score += headers_res.score_deduction
    
    if ports_res.risk_level == "HIGH":
        score += 30
    elif ports_res.risk_level == "MEDIUM":
        score += 15
        
    # Cap 100
    final_score = min(score, 100)
    
    # Determine Level
    level = "LOW"
    if final_score > 80:
        level = "CRITICAL"
    elif final_score > 50:
        level = "HIGH"
    elif final_score > 20:
        level = "MEDIUM"
        
    logger.info("scan_complete", target=url_str, score=final_score, level=level)
    
    return URLScanResponse(
        target_url=url_str,
        scan_timestamp=datetime.utcnow(),
        risk_score=final_score,
        risk_level=level,
        ssl_info=ssl_res,
        security_headers=headers_res,
        open_ports=ports_res.open_ports,
        whois_info=whois_res,
        blacklist_info=blacklist_res
    )
