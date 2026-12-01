"""Automated tests for CarbonPrism x AlloyDB Express Architecture Review Memory."""

from fastapi.testclient import TestClient

from app import app
from core import EMBEDDING_DIM, deterministic_embedding
from scann_router import choose_scann_leaves, compute_semantic_recall

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["seed_reviews_count"] == 6


def test_embedding_dimension_and_determinism() -> None:
    v1 = deterministic_embedding("Cloud Run + Spanner multi-region ledger")
    v2 = deterministic_embedding("Cloud Run + Spanner multi-region ledger")
    assert len(v1) == EMBEDDING_DIM
    assert v1 == v2


def test_review_memory_search_flags_finops_precedent() -> None:
    resp = client.post(
        "/api/review-memory/search",
        json={
            "project_name": "Global Payments Ledger v3",
            "cloud_pattern": "Multi-Region Spanner + Cloud Run",
            "architecture_summary": "Spanner ledger with 24 hour monthly billing spreadsheet estimate",
            "monthly_cost_usd": 64.80,
            "status_filter": "rejected",
            "top_k": 2,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["risk_alert"] is True
    assert len(body["matches"]) >= 1
    assert body["matches"][0]["review_code"] == "ARB-2026-001"


def test_query_aware_scann_budget_scales_with_selectivity() -> None:
    broad = choose_scann_leaves(filter_selectivity=0.80, total_leaves=100)
    tight = choose_scann_leaves(filter_selectivity=0.05, total_leaves=100)
    assert broad.strategy == "fast_probe"
    assert tight.strategy == "recall_guard"
    assert tight.num_leaves_to_search > broad.num_leaves_to_search


def test_semantic_recall_metric() -> None:
    score = compute_semantic_recall(
        retrieved_ids=["ARB-2026-001", "ARB-2026-003", "ARB-2026-005"],
        semantically_relevant_ids={"ARB-2026-001", "ARB-2026-002"},
    )
    assert score == 0.5
