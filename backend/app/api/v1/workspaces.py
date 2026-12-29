"""Workspace management endpoints scoped to organizations."""

import re

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_org_id, get_current_user
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models import User, Workspace
from app.schemas.auth import WorkspaceCreate, WorkspaceResponse

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:80] or "workspace"


@router.get("", response_model=list[WorkspaceResponse])
def list_workspaces(
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[Workspace]:
    return db.query(Workspace).filter(Workspace.organization_id == org_id).all()


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> Workspace:
    base_slug = _slugify(payload.name)
    slug = base_slug
    idx = 1
    while (
        db.query(Workspace)
        .filter(Workspace.organization_id == org_id, Workspace.slug == slug)
        .first()
    ):
        idx += 1
        slug = f"{base_slug}-{idx}"
    ws = Workspace(
        organization_id=org_id,
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        created_by_id=current_user.id,
    )
    db.add(ws)
    db.commit()
    db.refresh(ws)
    return ws


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> None:
    ws = (
        db.query(Workspace)
        .filter(Workspace.id == workspace_id, Workspace.organization_id == org_id)
        .first()
    )
    if not ws:
        raise NotFoundError("Workspace", workspace_id)
    db.delete(ws)
    db.commit()
