# ModelOps Database Design

All 22 core entities are implemented with normalized SQLAlchemy 2.0 ORM models in `backend/app/models/core.py` and managed via Alembic migrations in `backend/migrations/`.

## Core Entity Groups

- **Identity & Multi-tenancy:** `users`, `organizations`, `organization_memberships`, `workspaces`, `refresh_tokens`, `invitations`
- **Data Management:** `datasets`, `dataset_versions`, `dataset_columns`, `preprocessing_pipelines`
- **Training & Experiments:** `experiments`, `experiment_parameters`, `experiment_metrics`, `model_artifacts`
- **Registry & Serving:** `registered_models`, `model_versions`, `deployments`, `prediction_logs`
- **Monitoring & Governance:** `monitoring_metrics`, `monitoring_alerts`, `notifications`, `audit_logs`

## Storage Separation

Large CSV datasets and serialized `.joblib` model pipelines are stored on disk (local filesystem in dev, object-storage abstraction in production). Only metadata, storage paths, byte sizes, and SHA-256 checksums are stored in PostgreSQL.
