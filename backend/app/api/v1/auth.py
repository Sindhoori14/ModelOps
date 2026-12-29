"""Authentication endpoints."""

import re

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.core.security import hash_password
from app.db.session import get_db
from app.models import Organization, OrganizationMembership, User, Workspace
from app.schemas.auth import LoginRequest, RegisterRequest, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:80] or "default"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise ConflictError("An account with this email already exists")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role="ml_engineer",
    )
    db.add(user)
    db.flush()

    org_name = (payload.organization_name or f"{user.full_name}'s Organization").strip()
    base_slug = _slugify(org_name)
    slug = base_slug
    idx = 1
    while db.query(Organization).filter(Organization.slug == slug).first():
        idx += 1
        slug = f"{base_slug}-{idx}"

    org = Organization(name=org_name, slug=slug)
    db.add(org)
    db.flush()

    db.add(OrganizationMembership(user_id=user.id, organization_id=org.id, role="admin"))
    db.add(Workspace(organization_id=org.id, name="Default", slug="default", created_by_id=user.id))
    db.commit()
    db.refresh(user)
    return user


@router.post("/login")
def login(payload: "LoginRequest", db: Session = Depends(get_db)) -> dict:
    from app.core.errors import UnauthorizedError
    from app.core.security import verify_password

    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError("User account is disabled")
    return {"user": UserResponse.model_validate(user).model_dump(), "status": "authenticated"}
