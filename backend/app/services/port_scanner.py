import asyncio
import socket
from typing import List, Tuple
from urllib.parse import urlparse
import structlog
from app.schemas.scan import PortData

logger = structlog.get_logger()

COMMON_PORTS = [
    # Web-relevant ports only - Ports 21 (FTP), 25 (SMTP), 53 (DNS) are excluded
    # because most ISPs run transparent proxy services on them, causing false positives
    # when scanning from residential/campus networks
    22,   # SSH
    23,   # Telnet (Insecure)
    80,   # HTTP
    443,  # HTTPS
    445,  # SMB
    3306, # MySQL
    3389, # RDP
    5432, # PostgreSQL
    6379, # Redis
    8080, # HTTP-Alt
    8443, # HTTPS-Alt
    27017 # MongoDB
]

# ISP-commonly-intercepted ports that need STRICT protocol verification
# ISPs often accept TCP connections on these ports but serve their own proxy data
ISP_INTERCEPTED_PORTS = {21, 25, 53}


async def check_port(host: str, port: int, timeout: float = 2.0) -> Tuple[int, bool]:
    """
    Checks if a single port is truly open on the TARGET server (not ISP proxy).
    Uses protocol-specific verification to filter out ISP interceptions.
    """
    try:
        conn = asyncio.open_connection(host, port)
        reader, writer = await asyncio.wait_for(conn, timeout=timeout)
        
        is_real = False
        
        if port == 21:
            # FTP: Must receive "220" banner referencing the actual target
            try:
                banner = await asyncio.wait_for(reader.read(512), timeout=1.5)
                banner_str = banner.decode('utf-8', errors='ignore').strip()
                # Real FTP servers send "220 hostname FTP" or similar
                # ISP proxies send generic "220" or HTML redirects
                if banner_str.startswith('220') and ('ftp' in banner_str.lower() or host.split('.')[0] in banner_str.lower()):
                    is_real = True
                    logger.debug("ftp_real_banner", port=port, banner=banner_str[:80])
                else:
                    logger.debug("ftp_isp_intercept", port=port, banner=banner_str[:80])
            except:
                is_real = False
                
        elif port == 25:
            # SMTP: Must receive "220" banner with a valid mail server identifier
            try:
                banner = await asyncio.wait_for(reader.read(512), timeout=1.5)
                banner_str = banner.decode('utf-8', errors='ignore').strip()
                # Real SMTP: "220 mail.example.com ESMTP" 
                # ISP proxy: generic "220" or HTTP response
                if banner_str.startswith('220') and ('smtp' in banner_str.lower() or 'esmtp' in banner_str.lower() or 'mail' in banner_str.lower()):
                    is_real = True
                    logger.debug("smtp_real_banner", port=port, banner=banner_str[:80])
                else:
                    logger.debug("smtp_isp_intercept", port=port, banner=banner_str[:80])
            except:
                is_real = False
                
        elif port == 53:
            # DNS: Send a real DNS query for the target hostname and verify response
            try:
                # Build a minimal DNS query for the hostname (type A, class IN)
                import struct
                query_id = 0x1234
                # DNS header: ID, flags(standard query), QDCOUNT=1, ANCOUNT=0, NSCOUNT=0, ARCOUNT=0
                header = struct.pack('!HHHHHH', query_id, 0x0100, 1, 0, 0, 0)
                # Encode the hostname as DNS name
                parts = host.encode().split(b'.')
                qname = b''
                for part in parts:
                    qname += bytes([len(part)]) + part
                qname += b'\x00'
                # QTYPE=A (1), QCLASS=IN (1)
                question = qname + struct.pack('!HH', 1, 1)
                dns_query = header + question
                # TCP DNS requires a 2-byte length prefix
                writer.write(struct.pack('!H', len(dns_query)) + dns_query)
                await writer.drain()
                
                response = await asyncio.wait_for(reader.read(512), timeout=1.5)
                # Valid DNS response: at least 12 bytes, response ID matches, QR bit set
                if len(response) >= 14:
                    resp_id = struct.unpack('!H', response[2:4])[0]
                    resp_flags = struct.unpack('!H', response[4:6])[0]
                    if resp_id == query_id and (resp_flags & 0x8000):
                        is_real = True
                        logger.debug("dns_real_response", port=port)
                    else:
                        logger.debug("dns_isp_intercept", port=port)
                else:
                    logger.debug("dns_invalid_response", port=port, length=len(response))
            except:
                is_real = False

        elif port == 22:
            # SSH: Must receive "SSH-" banner
            try:
                banner = await asyncio.wait_for(reader.read(256), timeout=1.5)
                banner_str = banner.decode('utf-8', errors='ignore').strip()
                if banner_str.startswith('SSH-'):
                    is_real = True
                else:
                    is_real = False
            except:
                is_real = False

        elif port == 23:
            # Telnet: Check for telnet negotiation bytes (0xFF)
            try:
                banner = await asyncio.wait_for(reader.read(256), timeout=1.5)
                if banner and (banner[0] == 0xFF or len(banner) > 3):
                    is_real = True
            except:
                is_real = False
                
        elif port in {80, 8080}:
            # HTTP: Send HEAD request and verify HTTP response
            writer.write(b"HEAD / HTTP/1.0\r\nHost: " + host.encode() + b"\r\n\r\n")
            await writer.drain()
            try:
                response = await asyncio.wait_for(reader.read(256), timeout=1.5)
                resp_str = response.decode('utf-8', errors='ignore')
                if resp_str.startswith('HTTP/'):
                    is_real = True
            except:
                is_real = False
                
        elif port == 443:
            # HTTPS: TCP connect is sufficient (ISPs don't intercept 443)
            is_real = True
            
        else:
            # Other ports (databases, etc): TCP connect is sufficient
            is_real = True
            
        writer.close()
        await writer.wait_closed()
        return port, is_real
        
    except:
        return port, False


async def scan_ports(url: str) -> PortData:
    """
    Scans common ports for a given URL's hostname asynchronously.
    Uses banner verification to eliminate ISP proxy false positives.
    """
    parsed = urlparse(url)
    hostname = parsed.netloc or parsed.path
    if ':' in hostname:
        hostname = hostname.split(':')[0]
        
    try:
        loop = asyncio.get_running_loop()
        await loop.getaddrinfo(hostname, None)
    except Exception as e:
        logger.warning("port_scan_dns_failed", hostname=hostname, error=str(e))
        return PortData(open_ports=[], risk_level="UNKNOWN")

    # Create tasks for all ports
    tasks = [check_port(hostname, port) for port in COMMON_PORTS]
    
    # Run all concurrently
    results = await asyncio.gather(*tasks)
    
    open_ports = [port for port, is_open in results if is_open]
    
    # Risk Assessment
    risk = "LOW"
    critical_ports = {21, 22, 23, 3306, 3389, 27017}
    if any(p in critical_ports for p in open_ports):
        risk = "HIGH"
    elif len(open_ports) > 3:
        risk = "MEDIUM"

    logger.info("port_scan_complete", hostname=hostname, open_ports=open_ports, risk=risk)
    return PortData(open_ports=open_ports, risk_level=risk)
