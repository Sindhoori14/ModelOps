"""Tests for structured Model Card generation and Markdown export."""

from app.services.model_card import (
    build_model_card,
    render_model_card_markdown,
    summarize_readiness_badge,
)


def test_build_model_card_production_ready_when_complete():
    card = build_model_card(
        model_id="m-1",
        model_name="ChurnClassifier",
        task_type="classification",
        version_id="v-1",
        version_number=1,
        stage="production",
        status="ready",
        experiment_id="e-1",
        dataset_version_id="dv-1",
        artifact_id="a-1",
        metrics_snapshot={"accuracy": 0.9123456, "f1": 0.89},
        feature_schema={"tenure": {"type": "integer"}, "monthly_charges": {"type": "float"}},
        reference_stats={"tenure": {"mean": 24.0, "std": 12.0}},
    )
    assert card["readiness"]["ready_for_production"] is True
    assert card["readiness"]["passed_count"] == 6
    assert card["evaluation"]["metrics"]["accuracy"] == 0.912346
    assert card["input_contract"]["feature_count"] == 2


def test_build_model_card_flags_missing_lineage_and_baseline():
    card = build_model_card(
        model_id="m-2",
        model_name="PriceRegressor",
        task_type="regression",
        version_id="v-2",
        version_number=2,
        stage="none",
        status="draft",
    )
    assert card["readiness"]["ready_for_production"] is False
    assert any("baseline" in item.lower() for item in card["limitations"])
    assert any("schema" in item.lower() for item in card["limitations"])


def test_render_model_card_markdown_escapes_table_pipes():
    card = build_model_card(
        model_id="m-3",
        model_name="Risk|Model\nV1",
        task_type="classification",
        version_id="v-3",
        version_number=3,
        stage="staging",
        status="ready",
        metrics_snapshot={"accuracy": 0.88},
    )
    md = render_model_card_markdown(card)
    assert "Risk\\|Model V1" in md
    assert "| accuracy | `0.88` |" in md
    assert "## Readiness Checklist" in md
    assert summarize_readiness_badge(card).startswith("NOT READY (")
