from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, HttpUrl, Field

class SSLData(BaseModel):
    valid: bool
    issuer: Optional[str] = None
    expiry_date: Optional[str] = None
    days_remaining: Optional[int] = None
    risk_level: str = "UNKNOWN"
    subject: Optional[str] = None
    serial_number: Optional[str] = None

class HeaderData(BaseModel):
    missing: List[str]
    present: List[str]
    score_deduction: int = 0

class PortData(BaseModel):
    open_ports: List[int]
    risk_level: str = "LOW"

class WhoisData(BaseModel):
    registrar: Optional[str] = None
    creation_date: Optional[str] = None
    country: Optional[str] = None
    isp: Optional[str] = None

class ScanHelperResult(BaseModel):
    ssl: SSLData
    headers: HeaderData
    ports: PortData
    whois: Optional[WhoisData] = None

class URLScanRequest(BaseModel):
    url: HttpUrl

class URLScanResponse(BaseModel):
    target_url: str
    scan_timestamp: datetime
    risk_score: int = Field(ge=0, le=100) # 0-100
    risk_level: str # LOW, MEDIUM, HIGH, CRITICAL
    
    # Detailed Results
    ssl_info: SSLData
    security_headers: HeaderData
    open_ports: List[int]
    # potentially more
    whois_info: Optional[WhoisData] = None
    blacklist_info: Optional[dict] = None
