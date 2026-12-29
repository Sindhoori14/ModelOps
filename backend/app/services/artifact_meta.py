"""Format model artifact metadata safely without exposing internal filesystem roots."""


def format_artifact_public(artifact) -> dict:
    return {
        "id": artifact.id,
        "name": artifact.name,
        "artifact_type": artifact.artifact_type,
        "file_size_bytes": artifact.file_size_bytes,
        "checksum_sha256": artifact.checksum_sha256,
        "trusted_internal": artifact.trusted_internal,
        "schema_metadata": artifact.schema_metadata,
    }
