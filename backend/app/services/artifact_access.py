"""Artifact access control ensuring trusted internal provenance and org ownership."""

from app.core.errors import ForbiddenError, ModelOpsError


def assert_artifact_loadable(artifact, caller_org_id: str) -> None:
    if artifact.organization_id != caller_org_id:
        raise ForbiddenError("Artifact belongs to another organization")
    if not artifact.trusted_internal:
        raise ModelOpsError("Untrusted external artifact cannot be loaded", code="UNTRUSTED_ARTIFACT", status_code=403)
