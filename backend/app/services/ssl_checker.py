import ssl
import socket
import asyncio
from datetime import datetime
from urllib.parse import urlparse
import structlog
from app.schemas.scan import SSLData

logger = structlog.get_logger()

async def check_ssl(url: str) -> SSLData:
    """
    Asynchronously checks SSL certificate validity and expiry.
    """
    try:
        parsed = urlparse(url)
        hostname = parsed.netloc or parsed.path  # Handle cases where scheme is missing but preferably full URL provided
        
        # Remove port if present
        if ':' in hostname:
            hostname = hostname.split(':')[0]

        context = ssl.create_default_context()
        
        # Use asyncio.to_thread for the blocking socket operation
        def _get_cert():
            with socket.create_connection((hostname, 443), timeout=5) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    return ssock.getpeercert()

        cert = await asyncio.to_thread(_get_cert)
        
        # Parse Expiry
        # Example format: 'Mar 15 12:00:00 2026 GMT'
        expiry_fmt = r'%b %d %H:%M:%S %Y %Z'
        expiry_date = datetime.strptime(cert['notAfter'], expiry_fmt)
        days_remaining = (expiry_date - datetime.utcnow()).days
        
        issuer = dict(x[0] for x in cert.get('issuer', []))
        common_name = issuer.get('commonName', 'Unknown')
        organization = issuer.get('organizationName', common_name)

        subject_dict = dict(x[0] for x in cert.get('subject', []))
        subject_cn = subject_dict.get('commonName', 'Unknown')
        
        serial_number = cert.get('serialNumber', 'Unknown')

        risk = "LOW"
        if days_remaining < 7:
            risk = "CRITICAL"
        elif days_remaining < 30:
            risk = "HIGH"
        
        return SSLData(
            valid=True,
            issuer=organization,
            expiry_date=expiry_date.isoformat(),
            days_remaining=days_remaining,
            risk_level=risk,
            subject=subject_cn,
            serial_number=serial_number
        )

    except Exception as e:
        logger.warning("ssl_check_failed", url=url, error=str(e))
        return SSLData(
            valid=False,
            risk_level="CRITICAL",
            days_remaining=0,
            issuer="Unknown/Error"
        )
