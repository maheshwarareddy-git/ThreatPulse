import aiohttp
from typing import List
import structlog
from app.schemas.scan import HeaderData

logger = structlog.get_logger()

REQUIRED_HEADERS = [
    "Strict-Transport-Security",   # HSTS
    "Content-Security-Policy",     # CSP
    "X-Frame-Options",             # Clickjacking
    "X-Content-Type-Options",      # MIME Sniffing
    "Referrer-Policy",
    "Permissions-Policy"
]

async def check_headers(url: str) -> HeaderData:
    """
    Checks for the presence of security headers.
    """
    missing = []
    present = []
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=5, allow_redirects=True) as response:
                headers = response.headers
                
                for header in REQUIRED_HEADERS:
                    # Check case-insensitive (headers are usually case-insensitive but dict keys might vary)
                    # aiohttp headers are CIMultiDict, case-insensitive access works
                    if header in headers:
                        present.append(header)
                    else:
                        missing.append(header)
                        
    except Exception as e:
        logger.warning("header_check_failed", url=url, error=str(e))
        # If request fails, assume all missing
        return HeaderData(missing=REQUIRED_HEADERS, present=[], score_deduction=100)

    # Calculate basic penalty
    score_deduction = len(missing) * 10 
    
    return HeaderData(
        missing=missing, 
        present=present, 
        score_deduction=score_deduction
    )
