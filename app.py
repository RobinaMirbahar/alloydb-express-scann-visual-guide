"""CarbonPrism x AlloyDB Express — FastAPI Service for Multimodal Architecture Review Memory.

Zero-to-Running in Minutes:
- Runs locally with in-memory fallback or local PostgreSQL (Docker)
- Flip DATABASE_URL to AlloyDB Express (PostgreSQL 18, scale-to-zero) with ZERO code changes!
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from core import SEED_REVIEWS, deterministic_embedding, local_search

try:
    import psycopg
except ImportError:
    psycopg = None  # type: ignore

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

app = FastAPI(
    title="CarbonPrism x AlloyDB Express — Architecture Review Memory",
    version="1.0.0",
)


class BlueprintReviewRequest(BaseModel):
    project_name: str = Field(..., examples=["Checkout Microservices v3"])
    cloud_pattern: str = Field(..., examples=["Cloud Run + Spanner Multi-Region"])
    architecture_summary: str = Field(
        ...,
        examples=["Multi-region ledger on Cloud Run with Spanner and Pub/Sub outbox; budget table lists 24h billing."],
    )
    monthly_cost_usd: float = Field(default=0.0, ge=0.0)
    status_filter: str | None = Field(default=None, description="Optional filter: approved | rejected | needs_revision")
    top_k: int = Field(default=3, ge=1, le=10)


def _search_db(
    query_vec: list[float], top_k: int, status_filter: str | None
) -> tuple[list[dict[str, Any]], float, str]:
    if DATABASE_URL and psycopg is not None:
        vec_str = "[" + ",".join(f"{v:.6f}" for v in query_vec) + "]"
        where_clause = "WHERE status = %s " if status_filter else ""
        sql = (
            "SELECT review_code, project_name, cloud_pattern, status, risk_level, "
            "       monthly_cost_usd, cost_bug_found, bug_summary, "
            "       (embedding <=> %s::vector) AS cosine_distance "
            "FROM architecture_reviews "
            f"{where_clause}"
            "ORDER BY embedding <=> %s::vector "
            "LIMIT %s;"
        )
        params: tuple[Any, ...] = (
            (vec_str, status_filter, vec_str, top_k)
            if status_filter
            else (vec_str, vec_str, top_k)
        )
        t0 = time.perf_counter()
        try:
            with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
                with conn.cursor() as cur:
                    try:
                        cur.execute("SET scann.num_leaves_to_search = 5;")
                        engine = "alloydb_express_scann"
                    except Exception:
                        conn.rollback()
                        engine = "postgresql_pgvector"
                    cur.execute(sql, params)
                    rows = cur.fetchall()
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            results = [
                {
                    "review_code": r[0],
                    "project_name": r[1],
                    "cloud_pattern": r[2],
                    "status": r[3],
                    "risk_level": r[4],
                    "monthly_cost_usd": float(r[5]),
                    "cost_bug_found": bool(r[6]),
                    "bug_summary": r[7],
                    "cosine_distance": round(float(r[8]), 6),
                    "similarity": round(max(0.0, 1.0 - float(r[8])), 4),
                }
                for r in rows
            ]
            return results, latency_ms, engine
        except Exception:
            pass

    t0 = time.perf_counter()
    results = local_search(query_vec, top_k=top_k, status_filter=status_filter)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return results, latency_ms, "in_memory_fallback"


@app.get("/")
def serve_whiteboard_ui() -> FileResponse:
    return FileResponse(Path(__file__).resolve().parent / "static" / "index.html")


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "database_configured": bool(DATABASE_URL),
        "seed_reviews_count": len(SEED_REVIEWS),
    }


@app.post("/api/review-memory/search")
def search_review_memory(req: BlueprintReviewRequest) -> dict[str, Any]:
    """Retrieve similar past architecture reviews & FinOps bug patterns from AlloyDB Express."""
    query_text = f"{req.project_name} {req.cloud_pattern} {req.architecture_summary}"
    query_vec = deterministic_embedding(query_text)
    matches, latency_ms, engine = _search_db(query_vec, req.top_k, req.status_filter)
    high_risk_precedents = [m for m in matches if m["status"] == "rejected" or m["cost_bug_found"]]
    return {
        "query_project": req.project_name,
        "engine": engine,
        "latency_ms": latency_ms,
        "risk_alert": len(high_risk_precedents) > 0,
        "precedent_warning": (
            f"Found {len(high_risk_precedents)} similar past architecture(s) with rejections or FinOps bugs."
            if high_risk_precedents
            else "No historical FinOps or architecture rejection patterns matched."
        ),
        "matches": matches,
    }
