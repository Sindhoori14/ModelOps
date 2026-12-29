"""Defensive tenant isolation helpers."""

from app.core.errors import ForbiddenError


def assert_same_org(resource_org_id: str | None, caller_org_id: str) -> None:
    if not resource_org_id or resource_org_id != caller_org_id:
        raise ForbiddenError("Cross-organization resource access is forbidden")
