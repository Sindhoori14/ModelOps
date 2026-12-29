# Experiment Tracking

Every training run creates a persistent `Experiment` record with `ExperimentParameter`, `ExperimentMetric`, and SHA-256 checksummed `ModelArtifact` rows scoped by `organization_id`.
