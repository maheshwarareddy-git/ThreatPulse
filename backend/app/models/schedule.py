from typing import Optional
from sqlmodel import Field, SQLModel
from datetime import datetime

class ScheduleBase(SQLModel):
    user_id: int = Field(index=True, foreign_key="user.id")
    organization_id: Optional[int] = Field(default=None, index=True, foreign_key="organization.id")
    scan_type: str = Field(description="'url' or 'file'")
    target: str = Field(description="URL or filename to scan")
    frequency: str = Field(description="'daily', 'weekly', 'monthly'")
    is_active: bool = Field(default=True)
    last_run: Optional[datetime] = None

class Schedule(ScheduleBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ScheduleCreate(SQLModel):
    scan_type: str
    target: str
    frequency: str

class ScheduleRead(ScheduleBase):
    id: int
    organization_id: Optional[int] = None
    created_at: datetime
