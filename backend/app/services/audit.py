"""Append-only audit logging helper."""

from sqlalchemy.orm import Session

from app.core.logging import request_id_ctx
from app.models import AuditLog


def record_audit_event(
    db: Session,
    *,
    organization_id: str | None,
    actor_user_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    details: dict | None = None,
) -> AuditLog:
    entry = AuditLog(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
        request_id=request_id_ctx.get(),
    )
    db.add(entry)
    db.commit()
    return entry
