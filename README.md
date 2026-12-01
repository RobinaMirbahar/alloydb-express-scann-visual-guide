# A Visual Guide to Query-Aware Filtered Vector Search & Semantic Recall on AlloyDB Express & SCaNN

> **Bridging Google Research (QBAT, Filtered Vector Search, Semantic Recall) to Production AlloyDB Express** — From a local PostgreSQL prototype to a scale-to-zero, adaptive SCaNN + SQL-Native AI engine on Google Cloud.

![From Whiteboard Sketch to AlloyDB Express Memory](assets/fig1_multimodal_to_alloydb.jpg)

## Why This Project?
Cloud Architecture Review Boards (ARBs) and FinOps teams review dozens of whiteboard diagrams paired with cost spreadsheets every month. Reviewers frequently miss subtle mismatches (like pricing 24 hours instead of 720 hours/month) and lack a searchable memory of past rejected designs.

This repository shows how to go **from zero to running in minutes** using:
- **Gemini 4 Carbon** — Multimodal reasoning over whiteboard diagrams + FinOps tables.
- **AlloyDB Express (PostgreSQL 18)** — 2-second spin-up, **50 free CUs/month**, automatic **scale-to-zero** (\$0 idle), and 100% PostgreSQL compatibility.
- **AlloyDB `alloydb_scann` & `pgvector`** — Sub-15ms filtered vector search (`WHERE status = 'rejected' ORDER BY embedding <=> $1 LIMIT 3`).
- **AlloyDB AI Query Engine** — SQL-native `ai.if()` and `ai.classify()` governance checks directly inside PostgreSQL.

## Visual Guide Diagrams (`assets/`)
1. `assets/fig1_multimodal_to_alloydb.jpg` — From Whiteboard Sketch to AlloyDB Express Memory
2. `assets/fig2_zero_to_running_timeline.jpg` — Zero to Running in Minutes: Hackathon to Production
3. `assets/fig3_scann_vs_pgvector.jpg` — Inside AlloyDB SCaNN vs. Standard `pgvector`
4. `assets/fig4_sql_native_ai_triage.jpg` — SQL-Native Governance with AlloyDB AI Query Engine
5. `assets/fig5_architecture_review_loop.jpg` — Institutional Architecture Review Memory Loop

## Quick Start (Zero to Running in 60 Seconds)

### 1. Run Locally (Zero Setup / In-Memory Fallback or Docker PostgreSQL)
```bash
pip install -r requirements.txt
pytest -v
uvicorn app:app --reload --port 8080
```

Or with local PostgreSQL + `pgvector`:
```bash
docker compose up -d
export DATABASE_URL="postgresql://postgres:localdevpassword@localhost:5432/alloydb_reviews"
python seed.py
```

### 2. Flip 1 Environment Variable to AlloyDB Express (Zero Code Changes!)
```bash
export DATABASE_URL="postgresql://<USER>:<PASSWORD>@<ALLOYDB_EXPRESS_HOST>:5432/postgres"
python seed.py
uvicorn app:app --host 0.0.0.0 --port 8080
```

### 3. Query Architecture Review Memory
```bash
curl -X POST http://localhost:8080/api/review-memory/search \
  -H "Content-Type: application/json" \
  -d '{
    "project_name": "Global Payments Ledger v3",
    "cloud_pattern": "Multi-Region Spanner + Cloud Run",
    "architecture_summary": "Spanner ledger with 24 hour monthly billing spreadsheet estimate",
    "monthly_cost_usd": 64.80,
    "status_filter": "rejected",
    "top_k": 2
  }'
```

### 4. Run SQL-Native AI Governance in AlloyDB Studio
Run [`sql/ai_triage.sql`](sql/ai_triage.sql) directly in AlloyDB Studio to execute `ai.if()`, `ai.classify()`, and filtered `alloydb_scann` queries inside PostgreSQL.

## Full Walkthrough
Read the complete Maarten Grootendorst–style Visual Guide in [`VISUAL_GUIDE_ALLOYDB_EXPRESS_CARBON.md`](VISUAL_GUIDE_ALLOYDB_EXPRESS_CARBON.md).
