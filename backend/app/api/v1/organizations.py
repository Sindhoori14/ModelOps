"""Organization management endpoints."""

import re
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import ForbiddenError, NotFoundError
from app.core.security import generate_opaque_token, hash_token
from app.db.session import get_db
from app.models import Invitation, Organization, OrganizationMembership, User
from app.schemas.auth import MemberInviteRequest, OrganizationCreate, OrganizationResponse

router = APIRouter(prefix="/organizations", tags=["organizations"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:80] or "org"


@router.get("", response_model=list[OrganizationResponse])
def list_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Organization]:
    return (
        db.query(Organization)
        .join(OrganizationMembership, OrganizationMembership.organization_id == Organization.id)
        .filter(OrganizationMembership.user_id == current_user.id)
        .all()
    )


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Organization:
    base_slug = _slugify(payload.name)
    slug = base_slug
    idx = 1
    while db.query(Organization).filter(Organization.slug == slug).first():
        idx += 1
        slug = f"{base_slug}-{idx}"
    org = Organization(name=payload.name.strip(), slug=slug, description=payload.description)
    db.add(org)
    db.flush()
    db.add(OrganizationMembership(user_id=current_user.id, organization_id=org.id, role="admin"))
    db.commit()
    db.refresh(org)
    return org


@router.get("/{organization_id}/members")
def list_members(
    organization_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == current_user.id,
        )
        .first()
    )
    if not membership:
        raise ForbiddenError("Not a member of this organization")

    rows = (
        db.query(OrganizationMembership, User)
        .join(User, User.id == OrganizationMembership.user_id)
        .filter(OrganizationMembership.organization_id == organization_id)
        .all()
    )
    return [
        {"user_id": u.id, "email": u.email, "full_name": u.full_name, "role": m.role}
        for m, u in rows
    ]


@router.post("/{organization_id}/invitations", status_code=status.HTTP_201_CREATED)
def invite_member(
    organization_id: str,
    payload: MemberInviteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    org = db.query(Organization).filter(Organization.id == organization_id).first()
    if not org:
        raise NotFoundError("Organization", organization_id)
    membership = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == current_user.id,
        )
        .first()
    )
    if not membership or membership.role != "admin":
        raise ForbiddenError("Only organization admins can invite members")

    raw = generate_opaque_token(24)
    inv = Invitation(
        organization_id=organization_id,
        email=payload.email.lower(),
        role=payload.role,
        token_hash=hash_token(raw),
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        invited_by_id=current_user.id,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return {"id": inv.id, "email": inv.email, "role": inv.role, "status": inv.status}
