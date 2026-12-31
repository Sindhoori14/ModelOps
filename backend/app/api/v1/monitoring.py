"""Model monitoring, data drift detection, alerts, platform analytics, and CSV exports."""

import csv
import io
from datetime import datetime, timezone

import numpy as np
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_org_id, get_current_user, require_roles
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models import (
    Dataset,
    Deployment,
    Experiment,
    ModelVersion,
    MonitoringAlert,
    MonitoringMetric,
    PredictionLog,
    RegisteredModel,
    User,
)
from app.services.csv_safety import sanitize_csv_cell
from app.services.drift import classify_psi, compute_ks_drift, compute_psi
from app.services.slo_evaluator import evaluate_deployment_slo

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/dashboard/analytics")
def platform_analytics(
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    """Return real database-backed analytics for the main ModelOps dashboard."""
    total_datasets = db.query(Dataset).filter(Dataset.organization_id == org_id, Dataset.is_archived.is_(False)).count()
    total_experiments = db.query(Experiment).filter(Experiment.organization_id == org_id, Experiment.is_archived.is_(False)).count()
    total_models = db.query(RegisteredModel).filter(RegisteredModel.organization_id == org_id).count()
    active_deployments = db.query(Deployment).filter(Deployment.organization_id == org_id, Deployment.status == "active").count()
    total_predictions = db.query(PredictionLog).filter(PredictionLog.organization_id == org_id).count()
    open_alerts = db.query(MonitoringAlert).filter(MonitoringAlert.organization_id == org_id, MonitoringAlert.is_resolved.is_(False)).count()

    recent_exps = (
        db.query(Experiment)
        .filter(Experiment.organization_id == org_id)
        .order_by(Experiment.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "counts": {
            "total_datasets": total_datasets,
            "total_experiments": total_experiments,
            "total_registered_models": total_models,
            "active_deployments": active_deployments,
            "total_predictions": total_predictions,
            "open_alerts": open_alerts,
        },
        "recent_experiments": [
            {
                "id": e.id,
                "name": e.name,
                "algorithm": e.algorithm,
                "task_type": e.task_type,
                "status": e.status,
                "metrics": {m.key: m.value for m in e.metrics},
                "created_at": e.created_at.isoformat(),
            }
            for e in recent_exps
        ],
    }


@router.get("/deployments/{deployment_id}/metrics")
def deployment_metrics(
    deployment_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    dep = db.query(Deployment).filter(Deployment.id == deployment_id, Deployment.organization_id == org_id).first()
    if not dep:
        raise NotFoundError("Deployment", deployment_id)
    logs = (
        db.query(PredictionLog)
        .filter(PredictionLog.deployment_id == dep.id)
        .order_by(PredictionLog.created_at.desc())
        .limit(1000)
        .all()
    )
    latencies = [l.latency_ms for l in logs]
    errors = sum(1 for l in logs if l.is_error)
    total = len(logs)
    return {
        "deployment_id": dep.id,
        "prediction_count": total,
        "error_count": errors,
        "error_rate": round(errors / max(total, 1), 4),
        "avg_latency_ms": round(float(np.mean(latencies)), 3) if latencies else 0.0,
        "p95_latency_ms": round(float(np.percentile(latencies, 95)), 3) if latencies else 0.0,
    }


@router.get("/deployments/{deployment_id}/slo")
def deployment_slo_status(
    deployment_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    """Evaluate deployment latency, error-rate, and drift SLO compliance."""
    dep = db.query(Deployment).filter(Deployment.id == deployment_id, Deployment.organization_id == org_id).first()
    if not dep:
        raise NotFoundError("Deployment", deployment_id)
    logs = (
        db.query(PredictionLog)
        .filter(PredictionLog.deployment_id == dep.id)
        .order_by(PredictionLog.created_at.desc())
        .limit(1000)
        .all()
    )
    latencies = [l.latency_ms for l in logs]
    errors = sum(1 for l in logs if l.is_error)
    latest_psi = (
        db.query(MonitoringMetric)
        .filter(MonitoringMetric.deployment_id == dep.id, MonitoringMetric.metric_name == "psi")
        .order_by(MonitoringMetric.created_at.desc())
        .first()
    )
    evaluation = evaluate_deployment_slo(
        latencies,
        errors,
        max_observed_psi=float(latest_psi.metric_value) if latest_psi else None,
    )
    return {"deployment_id": dep.id, **evaluation}


@router.post("/deployments/{deployment_id}/drift-check")
def run_drift_check(
    deployment_id: str,
    psi_threshold: float = Query(default=0.25, gt=0.0),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    dep = db.query(Deployment).filter(Deployment.id == deployment_id, Deployment.organization_id == org_id).first()
    if not dep:
        raise NotFoundError("Deployment", deployment_id)
    mv = db.query(ModelVersion).filter(ModelVersion.id == dep.model_version_id).first()
    ref_stats = (mv.reference_stats or {}) if mv else {}

    logs = (
        db.query(PredictionLog)
        .filter(PredictionLog.deployment_id == dep.id, PredictionLog.is_error.is_(False))
        .order_by(PredictionLog.created_at.desc())
        .limit(500)
        .all()
    )
    feature_results: dict[str, dict] = {}
    alerts_created: list[dict] = []

    for feature, ref in ref_stats.items():
        if ref.get("type") != "numeric":
            continue
        actual_vals = []
        for lg in logs:
            v = (lg.input_payload or {}).get(feature)
            if isinstance(v, (int, float)):
                actual_vals.append(float(v))
        if not actual_vals:
            continue
        psi = compute_psi(ref.get("hist_counts", []), actual_vals, ref.get("bin_edges", []))
        ks = compute_ks_drift(ref.get("sample_values", []), actual_vals)
        status_label = classify_psi(psi)
        feature_results[feature] = {"psi": psi, "psi_status": status_label, **ks}

        db.add(
            MonitoringMetric(
                organization_id=org_id,
                deployment_id=dep.id,
                metric_name=f"psi.{feature}",
                metric_value=psi,
                metric_type="data_drift",
                details={"psi_status": status_label, **ks},
            )
        )
        if psi >= psi_threshold:
            alert = MonitoringAlert(
                organization_id=org_id,
                deployment_id=dep.id,
                alert_type="data_drift",
                severity="warning" if psi < 0.5 else "critical",
                message=f"Input data drift detected on feature '{feature}' (PSI={psi}). Note: this measures distribution shift, not confirmed accuracy degradation.",
                metric_name=f"psi.{feature}",
                threshold=psi_threshold,
                observed_value=psi,
            )
            db.add(alert)
            alerts_created.append({"feature": feature, "psi": psi, "severity": alert.severity})

    db.commit()
    return {
        "deployment_id": dep.id,
        "evaluated_predictions": len(logs),
        "drift_type": "input_data_drift",
        "note": "Data drift does not confirm concept drift or accuracy degradation without ground-truth labels.",
        "features": feature_results,
        "alerts_created": alerts_created,
    }


@router.get("/deployments/{deployment_id}/history")
def monitoring_history(
    deployment_id: str,
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = (
        db.query(MonitoringMetric)
        .filter(MonitoringMetric.deployment_id == deployment_id, MonitoringMetric.organization_id == org_id)
        .order_by(MonitoringMetric.recorded_at.desc())
        .limit(200)
        .all()
    )
    return [
        {
            "id": r.id,
            "metric_name": r.metric_name,
            "metric_value": r.metric_value,
            "metric_type": r.metric_type,
            "details": r.details,
            "recorded_at": r.recorded_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/alerts")
def list_alerts(
    resolved: bool | None = Query(default=None),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> list[dict]:
    q = db.query(MonitoringAlert).filter(MonitoringAlert.organization_id == org_id)
    if resolved is not None:
        q = q.filter(MonitoringAlert.is_resolved.is_(resolved))
    return [
        {
            "id": a.id,
            "deployment_id": a.deployment_id,
            "alert_type": a.alert_type,
            "severity": a.severity,
            "message": a.message,
            "metric_name": a.metric_name,
            "threshold": a.threshold,
            "observed_value": a.observed_value,
            "is_resolved": a.is_resolved,
            "created_at": a.created_at.isoformat(),
        }
        for a in q.order_by(MonitoringAlert.created_at.desc()).all()
    ]


@router.post("/alerts/{alert_id}/resolve")
def resolve_alert(
    alert_id: str,
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> dict:
    _ = current_user
    alert = db.query(MonitoringAlert).filter(MonitoringAlert.id == alert_id, MonitoringAlert.organization_id == org_id).first()
    if not alert:
        raise NotFoundError("MonitoringAlert", alert_id)
    alert.is_resolved = True
    alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": alert.id, "is_resolved": True}


@router.get("/reports/experiments.csv")
def export_experiments_csv(
    org_id: str = Depends(get_current_org_id),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    exps = db.query(Experiment).filter(Experiment.organization_id == org_id).order_by(Experiment.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "name", "task_type", "algorithm", "status", "duration_seconds", "created_at", "metrics"])
    for e in exps:
        writer.writerow([
            sanitize_csv_cell(e.id),
            sanitize_csv_cell(e.name),
            sanitize_csv_cell(e.task_type),
            sanitize_csv_cell(e.algorithm),
            sanitize_csv_cell(e.status),
            sanitize_csv_cell(e.duration_seconds),
            sanitize_csv_cell(e.created_at.isoformat()),
            sanitize_csv_cell(str({m.key: m.value for m in e.metrics})),
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=modelops_experiments.csv"},
    )
