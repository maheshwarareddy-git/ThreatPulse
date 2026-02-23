from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from typing import List

from app.core.database import get_session
from app.api.deps import get_current_user
from app.models.user import User
from app.models.organization import (
    Organization,
    OrganizationCreate,
    OrganizationRead,
    OrgMembership,
    OrgMembershipCreate,
    OrgMembershipRead
)

router = APIRouter()

@router.post("/", response_model=OrganizationRead)
async def create_organization(
    org_in: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new organization and make the creator an admin.
    """
    org = Organization(**org_in.dict())
    session.add(org)
    await session.commit()
    await session.refresh(org)

    membership = OrgMembership(
        user_id=current_user.id,
        organization_id=org.id,
        role="admin"
    )
    session.add(membership)
    await session.commit()

    return org

@router.get("/", response_model=List[OrganizationRead])
async def list_organizations(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """
    List all organizations the current user belongs to.
    """
    query = select(Organization).join(OrgMembership).where(OrgMembership.user_id == current_user.id)
    result = await session.execute(query)
    orgs = result.scalars().all()
    return orgs

@router.post("/{org_id}/members", response_model=OrgMembershipRead)
async def invite_member(
    org_id: int,
    member_in: OrgMembershipCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """
    Invite a user to an organization by email.
    Only admins can invite.
    """
    # Verify current user is an admin of this org
    admin_query = select(OrgMembership).where(
        OrgMembership.user_id == current_user.id,
        OrgMembership.organization_id == org_id,
        OrgMembership.role == "admin"
    )
    admin_result = await session.execute(admin_query)
    is_admin = admin_result.scalars().first()
    if not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized to invite to this org")

    # Find the user by email
    user_query = select(User).where(User.email == member_in.email)
    user_result = await session.execute(user_query)
    user_to_add = user_result.scalars().first()
    if not user_to_add:
        raise HTTPException(status_code=404, detail="User with this email not found")

    # Check if they are already a member
    exist_query = select(OrgMembership).where(
        OrgMembership.user_id == user_to_add.id,
        OrgMembership.organization_id == org_id
    )
    exist_result = await session.execute(exist_query)
    if exist_result.scalars().first():
        raise HTTPException(status_code=400, detail="User is already a member")

    # Add the membership
    membership = OrgMembership(
        user_id=user_to_add.id,
        organization_id=org_id,
        role=member_in.role
    )
    session.add(membership)
    await session.commit()
    await session.refresh(membership)
    
    return membership

@router.get("/{org_id}/members", response_model=List[OrgMembershipRead])
async def list_members(
    org_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """
    List members of an organization. User must be a member.
    """
    # Verify user is a member
    mem_query = select(OrgMembership).where(
        OrgMembership.user_id == current_user.id,
        OrgMembership.organization_id == org_id
    )
    mem_result = await session.execute(mem_query)
    if not mem_result.scalars().first():
        raise HTTPException(status_code=403, detail="Not a member of this organization")

    query = select(OrgMembership).where(OrgMembership.organization_id == org_id)
    result = await session.execute(query)
    members = result.scalars().all()
    return members
