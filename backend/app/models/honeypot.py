from typing import Optional
from sqlmodel import Field, SQLModel, Column
from sqlalchemy import Text
from datetime import datetime

class HoneypotAttackBase(SQLModel):
    timestamp: str = Field(index=True)
    source_ip: str = Field(index=True)
    source_country: str = "Unknown"
    source_code: str = "un"
    city: str = "Unknown"
    source_lat: float = 0.0
    source_lng: float = 0.0
    org: str = "Unknown"
    asn: str = "Unknown"
    username: str
    password: str
    attack_type: str = "SSH Brute Force"
    target_port: int = 22
    severity: str = "MEDIUM"

class HoneypotAttack(HoneypotAttackBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class HoneypotAttackCreate(HoneypotAttackBase):
    pass

class HoneypotAttackRead(HoneypotAttackBase):
    id: int
    created_at: datetime
