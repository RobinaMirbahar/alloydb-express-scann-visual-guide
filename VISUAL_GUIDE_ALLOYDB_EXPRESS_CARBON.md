# A Visual Guide to Query-Aware Filtered Vector Search & Semantic Recall on AlloyDB Express & SCaNN

*Bridging 3 Google Research breakthroughs (QBAT, Filtered Vector Search, and Semantic Recall) into a scale-to-zero AlloyDB Express + Gemini 4 Carbon architecture—with zero code changes from local PostgreSQL.*

![A Visual Guide to AlloyDB Express — Hero Cover](assets/hero_visual_guide_alloydb_carbon.jpg)

---

Every AI engineer knows the **"Prototype-to-Production Cliff."**

On Friday night, you spin up PostgreSQL + `pgvector` in Docker and build a working AI app in two hours. On Monday morning, someone asks to deploy it—and suddenly you are juggling a managed relational database, a standalone vector database, a Python ETL worker, and an always-on cluster billing you 24/7 while idle.

**AlloyDB Express** (PostgreSQL 18) removes that cliff completely. It spins up in **under 2 seconds**, pauses automatically after 15 minutes of inactivity (**scale-to-zero**), includes **50 free CUs/month**, and bundles Google's **`alloydb_scann`** vector index and **SQL-native AI Query Engine** inside standard PostgreSQL.

In this visual guide, we'll build a real enterprise system—an **Architecture Review Board (ARB) & FinOps Memory Agent** powered by **Gemini 4 Carbon** and **AlloyDB Express**—and break down every layer visually.

---

## Part 1: The Real-World Problem (Why Agents Need Structured + Vector Memory)

Platform and FinOps teams review dozens of system architecture diagrams (whiteboards, Lucidchart, Excalidraw) paired with cost spreadsheets every month.

Two things go wrong constantly:
1. **Cross-modal blind spots:** A diagram shows multi-region active-active, while the spreadsheet accidentally prices **24 hours instead of 720 hours/month** (\$64.80 vs. \$1,944/mo).
2. **Institutional amnesia:** Teams have no searchable memory of *past rejected designs*, so the same billing bug or outage pattern slips through again six months later.

![1. From Whiteboard Sketch to AlloyDB Express Memory](assets/fig1_multimodal_to_alloydb.jpg)

> **Key Insight:** An AI agent doesn't just need "vector search." It needs **relational filters** (`WHERE status = 'rejected'`, `monthly_cost_usd > 1000`) combined with **semantic recall** (`embedding <=> $1`) in a single ACID transaction.

With **Gemini 4 Carbon**, the agent inspects the whiteboard PNG and the FinOps CSV together, flags the 30× billing bug, and outputs structured JSON plus a `768-d` embedding. **AlloyDB Express** stores both in one PostgreSQL table.

---

## Part 2: Zero to Running in Minutes (100% PostgreSQL Compatibility)

The biggest fear teams have with managed cloud databases is **vendor lock-in**. If you rewrite your queries for a proprietary database, you can never leave.

AlloyDB Express is **100% PostgreSQL-compatible**. You develop locally against standard Docker PostgreSQL + `pgvector`, run your `pytest` suite, and then flip **one environment variable** (`DATABASE_URL`) to point at AlloyDB Express.

![2. Zero to Running in Minutes: Hackathon to Production](assets/fig2_zero_to_running_timeline.jpg)

Notice how the schema gracefully enables `alloydb_scann` on AlloyDB Express while falling back cleanly to `pgvector` HNSW on local Docker PostgreSQL:

```sql
CREATE EXTENSION IF NOT EXISTS vector;

DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS alloydb_scann;
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'Using pgvector HNSW locally; alloydb_scann activates automatically on AlloyDB.';
END $$;

CREATE TABLE IF NOT EXISTS architecture_reviews (
    id                   SERIAL PRIMARY KEY,
    review_code          TEXT UNIQUE NOT NULL,
    project_name         TEXT NOT NULL,
    cloud_pattern        TEXT NOT NULL,
    status               TEXT NOT NULL CHECK (status IN ('approved', 'rejected', 'needs_revision')),
    risk_level           TEXT NOT NULL CHECK (risk_level IN ('low', 'medium', 'high', 'critical')),
    monthly_cost_usd     NUMERIC(12, 2) NOT NULL,
    cost_bug_found       BOOLEAN NOT NULL DEFAULT FALSE,
    bug_summary          TEXT NOT NULL,
    architecture_summary TEXT NOT NULL,
    embedding            vector(768) NOT NULL,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### Live Hands-On: Spinning Up AlloyDB Express in Google Cloud Console

![AlloyDB Express — Get Started at No Charge](assets/console_03_alloydb_express_card.jpg)

![Creating an AlloyDB Express Cluster (PostgreSQL 18, 50 Free CUs/mo)](assets/console_04_create_express_modal.jpg)

![AlloyDB Express Ready in AlloyDB Studio](assets/console_05_alloydb_studio_ready.jpg)

---

## Part 3: Inside AlloyDB SCaNN vs. Standard `pgvector`

Why does **AlloyDB SCaNN** matter once your agent memory grows?

Standard `pgvector` HNSW builds a dense, memory-heavy navigation graph. When you add a SQL filter like `WHERE status = 'rejected'`, HNSW often has to traverse huge portions of the graph to find enough matching neighbors.

**AlloyDB SCaNN** takes a different approach: it partitions the vector space into **tree leaves**, compresses vectors with **SQ8 anisotropic quantization**, and only probes the top `num_leaves_to_search` clusters.

![3. Inside AlloyDB SCaNN vs. Standard pgvector](assets/fig3_scann_vs_pgvector.jpg)

```sql
CREATE INDEX idx_arch_reviews_scann
ON architecture_reviews
USING scann (embedding cosine)
WITH (num_leaves = 10);

SET scann.num_leaves_to_search = 5;

SELECT review_code, project_name, monthly_cost_usd, bug_summary
FROM architecture_reviews
WHERE status = 'rejected'
ORDER BY embedding <=> $1::vector
LIMIT 3;
```

The result: **sub-15ms filtered recall** with a fraction of the RAM footprint—and zero external vector database to sync.

---

## Part 4: SQL-Native Governance with the AlloyDB AI Query Engine

Traditionally, if you wanted an LLM to audit rows in your database, you had to write a brittle pipeline:

`Export DB → Python ETL Script → Rate-Limited LLM Loop → Re-ingest Results`

With the **AlloyDB AI Query Engine**, Gemini operators (`ai.if()`, `ai.classify()`, `ai.rank()`) execute **directly inside PostgreSQL** with automatic Smart Batching.

![4. SQL-Native Governance with AlloyDB AI Query Engine](assets/fig4_sql_native_ai_triage.jpg)

```sql
SELECT
    review_code,
    project_name,
    ai.classify(
        content => architecture_summary || ' | ' || bug_summary,
        categories => ARRAY['FinOps_Anomaly', 'Vector_Scale_Ready', 'Security_Compliant', 'Over_Provisioned']
    ) AS governance_tag
FROM architecture_reviews
WHERE ai.if(
    prompt => 'Does this review describe a billing multiplier or unit-conversion cost bug? ' || bug_summary
);
```

### Live Hands-On: Filtered `alloydb_scann` Results in AlloyDB Studio

Running the filtered SCaNN query (`WHERE status = 'rejected' ORDER BY embedding <=> ...`) live on **AlloyDB Express** returns the top matching rejected architecture precedents (`ARB-2026-001` at `0.9986` similarity and `ARB-2026-002` at `0.9947` similarity) in a single SQL query:

![Live AlloyDB SCaNN Filtered Vector Search Results in AlloyDB Studio](assets/console_07_scann_live_results.jpg)

![AlloyDB Studio Query Plan — Sub-Millisecond Filtered Vector Execution](assets/console_08_query_plan_sub_ms.jpg)

---

## Part 5: Putting It All Together — The Institutional Memory Loop

When you combine **Gemini 4 Carbon** + **AlloyDB Express** + **SCaNN** + **SQL-Native AI**, every architecture review makes your system smarter—at **\$0 idle cost** between review cycles:

![5. Institutional Architecture Review Memory Loop](assets/fig5_architecture_review_loop.jpg)

1. **Ingest:** Drop in a new whiteboard architecture diagram + FinOps CSV.
2. **Reason & Embed:** Gemini 4 Carbon checks cross-modal math and creates a `768-d` embedding.
3. **Recall (`<15ms`):** AlloyDB SCaNN queries past rejected precedents with SQL filters.
4. **Alert & Persist:** The reviewer gets an instant warning (*"We rejected a similar 24h vs. 720h billing bug in `ARB-2026-001`!"*) and saves the decision back into AlloyDB.

---

## What to Remember (TL;DR)

| Stage | Tool | Why It Matters |
| :--- | :--- | :--- |
| **Local Dev** | Docker PostgreSQL + `pgvector` | Zero cloud friction; standard SQL & `pytest` |
| **Cloud Prototype** | **AlloyDB Express** (PG 18) | 2-second spin-up, 50 free CUs/mo, **scale-to-zero (\$0 idle)** |
| **Fast Filtered Recall** | **`alloydb_scann`** | Tree partitioning + SQ8 quantization → `<15ms` filtered search |
| **In-DB Reasoning** | **AlloyDB AI Query Engine** | `ai.if()` & `ai.classify()` directly in SQL (no ETL glue) |
| **Enterprise Scale** | **Full AlloyDB Cluster** | 1-click upgrade with zero code changes |

---

*Open-source code, SQL scripts, `docker-compose.yml`, and automated tests are available in the GitHub repo. Built for **#AlloyDBSprint** (November 2026).*
