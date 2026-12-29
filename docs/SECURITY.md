# ModelOps Security Review

- **Authentication:** bcrypt password hashing (`rounds=12`), short-lived JWT access tokens, SHA-256 hashed rotating refresh tokens with replay revocation.
- **Authorization:** Backend RBAC (`admin`, `ml_engineer`, `data_scientist`, `viewer`) + strict `organization_id` tenant scoping on every resource endpoint.
- **Artifact Safety:** Model artifacts are generated solely by trusted internal pipelines, SHA-256 verified before `joblib.load()`, and stored outside database rows. Arbitrary external pickle uploads are never accepted.
- **Upload Safety:** Extension allowlist (`.csv`), size limits, root-jailed storage path validation, CSV formula-injection sanitization on exports.
- **Auditability:** Append-only `AuditLog` entries with correlation `request_id`.
