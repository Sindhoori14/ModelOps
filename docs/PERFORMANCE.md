# Performance & Query Optimization

Key composite indexes:
- `ix_datasets_org_workspace (organization_id, workspace_id)`
- `ix_experiments_org_status (organization_id, status)`
- `ix_deployments_org_status (organization_id, status)`
- `ix_prediction_logs_deployment_created (deployment_id, created_at)`
- `ix_monitoring_metrics_deployment_recorded (deployment_id, recorded_at)`
