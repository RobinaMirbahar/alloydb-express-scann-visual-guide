"""Deterministic 768-d embedding & seed dataset for CarbonPrism x AlloyDB Express."""

from __future__ import annotations

import hashlib
import math
from typing import Any

EMBEDDING_DIM = 768

SEED_REVIEWS: list[dict[str, Any]] = [
    {
        "review_code": "ARB-2026-001",
        "project_name": "Global Payments Ledger v2",
        "cloud_pattern": "Multi-Region Spanner + Cloud Run",
        "status": "rejected",
        "risk_level": "critical",
        "monthly_cost_usd": 1944.00,
        "cost_bug_found": True,
        "bug_summary": "Spreadsheet priced 24 hours instead of 720 hours/month (30x under-estimate: $64.80 vs $1,944/mo).",
        "architecture_summary": "Multi-region active-active ledger with Cloud Run Gen2 API, Pub/Sub outbox, and Spanner 1-node regional mismatch.",
    },
    {
        "review_code": "ARB-2026-002",
        "project_name": "Telemetry Lakehouse Ingest",
        "cloud_pattern": "GKE Autopilot + BigQuery + GCS",
        "status": "rejected",
        "risk_level": "high",
        "monthly_cost_usd": 4120.00,
        "cost_bug_found": True,
        "bug_summary": "10x byte-to-terabyte decimal shift (3.888 TB estimated vs 38.88 TB actual monthly ingest).",
        "architecture_summary": "High-throughput IoT ingestion pipeline writing Parquet to GCS and streaming into BigQuery without partitioning.",
    },
    {
        "review_code": "ARB-2026-003",
        "project_name": "SaaS Support Triage Copilot",
        "cloud_pattern": "Cloud Run + AlloyDB Express + Gemini",
        "status": "approved",
        "risk_level": "low",
        "monthly_cost_usd": 42.50,
        "cost_bug_found": False,
        "bug_summary": "No cost discrepancy; AlloyDB Express scale-to-zero covers bursty support traffic within 50 free CUs/mo.",
        "architecture_summary": "Serverless FastAPI on Cloud Run backed by AlloyDB Express (PostgreSQL 18) with SCaNN vector index and SQL-native AI triage.",
    },
    {
        "review_code": "ARB-2026-004",
        "project_name": "Realtime Fraud Detection Mesh",
        "cloud_pattern": "Cloud Run + AlloyDB SCaNN + Vertex AI",
        "status": "approved",
        "risk_level": "medium",
        "monthly_cost_usd": 680.00,
        "cost_bug_found": False,
        "bug_summary": "Validated p95 < 20ms with filtered SCaNN vector search and async SKIP LOCKED Gemini triage.",
        "architecture_summary": "Two-speed payment fraud architecture combining OLTP ledger writes and 768-d behavioral vector search in AlloyDB.",
    },
    {
        "review_code": "ARB-2026-005",
        "project_name": "Hackathon RAG Prototype",
        "cloud_pattern": "Next.js + Cloud Run + AlloyDB Express",
        "status": "needs_revision",
        "risk_level": "medium",
        "monthly_cost_usd": 195.00,
        "cost_bug_found": True,
        "bug_summary": "Provisioned always-on 8 vCPU cluster for a low-traffic prototype instead of AlloyDB Express scale-to-zero.",
        "architecture_summary": "Internal document RAG app with Next.js frontend, Cloud Run API, and pgvector embeddings.",
    },
    {
        "review_code": "ARB-2026-006",
        "project_name": "Multi-Tenant Analytics Portal",
        "cloud_pattern": "Cloud Run + AlloyDB Express + Secure Views",
        "status": "approved",
        "risk_level": "low",
        "monthly_cost_usd": 85.00,
        "cost_bug_found": False,
        "bug_summary": "Verified row-level isolation via Parameterized Secure Views; zero cross-tenant leakage.",
        "architecture_summary": "Natural-language-to-SQL BI portal using AlloyDB Express with strict tenant_id parameterized views.",
    },
]


def deterministic_embedding(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Generate a deterministic, unit-normalized 768-d semantic hash vector for local/offline tests."""
    tokens = [t.strip(".,:;()[]{}!?\"'").lower() for t in text.split() if t.strip()]
    vec = [0.0] * dim
    if not tokens:
        vec[0] = 1.0
        return vec
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        for i in range(0, 32, 4):
            idx = int.from_bytes(digest[i : i + 2], "big") % dim
            sign = 1.0 if (digest[i + 2] % 2 == 0) else -1.0
            weight = 1.0 + (digest[i + 3] / 255.0)
            vec[idx] += sign * weight
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def cosine_distance(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return round(1.0 - (dot / (na * nb)), 6)


def local_search(
    query_vec: list[float],
    top_k: int = 3,
    status_filter: str | None = None,
) -> list[dict[str, Any]]:
    """In-memory cosine fallback when ALLOYDB_DSN is not configured."""
    scored: list[dict[str, Any]] = []
    for row in SEED_REVIEWS:
        if status_filter and row["status"] != status_filter:
            continue
        emb = deterministic_embedding(
            f"{row['project_name']} {row['cloud_pattern']} {row['bug_summary']} {row['architecture_summary']}"
        )
        dist = cosine_distance(query_vec, emb)
        scored.append(
            {
                "review_code": row["review_code"],
                "project_name": row["project_name"],
                "cloud_pattern": row["cloud_pattern"],
                "status": row["status"],
                "risk_level": row["risk_level"],
                "monthly_cost_usd": row["monthly_cost_usd"],
                "cost_bug_found": row["cost_bug_found"],
                "bug_summary": row["bug_summary"],
                "cosine_distance": dist,
                "similarity": round(max(0.0, 1.0 - dist), 4),
            }
        )
    scored.sort(key=lambda r: r["cosine_distance"])
    return scored[:top_k]
