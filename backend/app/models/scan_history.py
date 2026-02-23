from typing import Optional
from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text
from datetime import datetime


class ScanHistoryBase(SQLModel):
    scan_type: str = Field(index=True)          # "url" or "file"
    target: str                                  # URL or filename
    risk_score: int = Field(default=0, ge=0, le=100)
    risk_level: str = "LOW"
    result_json: str = Field(sa_column=Column(Text))  # Full JSON result


class ScanHistory(ScanHistoryBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="user.id")
    organization_id: Optional[int] = Field(default=None, index=True, foreign_key="organization.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ScanHistoryCreate(SQLModel):
    scan_type: str
    target: str
    risk_score: int = 0
    risk_level: str = "LOW"
    result_json: str


class ScanHistoryRead(ScanHistoryBase):
    id: int
    user_id: int
    organization_id: Optional[int] = None
    created_at: datetime
