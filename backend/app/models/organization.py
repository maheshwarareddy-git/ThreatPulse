from typing import Optional, List
from sqlmodel import Field, SQLModel, Relationship
from datetime import datetime

class OrgMembershipBase(SQLModel):
    user_id: int = Field(foreign_key="user.id", primary_key=True)
    organization_id: int = Field(foreign_key="organization.id", primary_key=True)
    role: str = Field(default="viewer", description="'admin' or 'viewer'")

class OrgMembership(OrgMembershipBase, table=True):
    created_at: datetime = Field(default_factory=datetime.utcnow)

class OrganizationBase(SQLModel):
    name: str = Field(index=True)
    description: Optional[str] = None

class Organization(OrganizationBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class OrganizationCreate(OrganizationBase):
    pass

class OrganizationRead(OrganizationBase):
    id: int
    created_at: datetime

class OrgMembershipCreate(SQLModel):
    email: str
    role: str = "viewer"

class OrgMembershipRead(SQLModel):
    user_id: int
    organization_id: int
    role: str
    created_at: datetime
    # We might add user details here later if needed
