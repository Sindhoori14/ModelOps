# ModelOps Architecture

## System Overview

ModelOps is a layered, multi-tenant Machine Learning Lifecycle Management Platform.

```
┌────────────────────────────────────────────────────────────────┐
│                        React + Vite SPA                        │
│  (React Router · TanStack Query · RHF/Zod · Recharts · Tailwind)│
└───────────────────────────────┬────────────────────────────────┘
                                │ HTTPS / REST JSON
┌───────────────────────────────▼────────────────────────────────┐
│                      FastAPI Backend API                       │
│  Auth/RBAC · Datasets · EDA · Preprocessing · Training ·       │
│  Experiments · Registry · Deployments · Monitoring · Audit     │
└──────┬────────────────────────┬────────────────────────┬───────┘
       │                        │                        │
┌──────▼──────┐          ┌──────▼──────┐          ┌──────▼──────┐
│ PostgreSQL  │          │    Redis    │          │ Local/Object│
│ (Metadata & │          │  & Celery   │          │   Storage   │
│  Lineage)   │          │   Workers   │          │ (CSVs/Models)│
└─────────────┘          └─────────────┘          └─────────────┘
```

## Key Architectural Principles

1. **Tenant Isolation:** Every dataset, experiment, registered model, artifact, deployment, prediction log, and monitoring alert carries an `organization_id` foreign key and is authorized on the backend.
2. **Leakage Prevention:** Preprocessing pipelines (`SimpleImputer`, encoders, scalers) are fit exclusively on training splits and persisted as part of the Scikit-learn `Pipeline`.
3. **Artifact Safety:** Serialized model artifacts are generated solely by trusted internal training workflows, checksummed with SHA-256, stored outside database rows, and never loaded from arbitrary user uploads.
4. **Honest Monitoring:** Data drift detection (PSI & KS test) is explicitly distinguished from concept drift and true prediction-quality degradation (which requires ground-truth labels).
