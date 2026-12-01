-- AlloyDB Express (PostgreSQL 18) Schema for CarbonPrism Architecture Review Memory
-- Zero-to-Running in Minutes: 100% standard PostgreSQL + pgvector + optional alloydb_scann

CREATE EXTENSION IF NOT EXISTS vector;

-- Optional on AlloyDB / AlloyDB Express (gracefully skipped on stock PostgreSQL):
DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS alloydb_scann;
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'alloydb_scann not available in this environment; using pgvector HNSW fallback.';
END $$;

CREATE TABLE IF NOT EXISTS architecture_reviews (
    id              SERIAL PRIMARY KEY,
    review_code     TEXT UNIQUE NOT NULL,
    project_name    TEXT NOT NULL,
    cloud_pattern   TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('approved', 'rejected', 'needs_revision')),
    risk_level      TEXT NOT NULL CHECK (risk_level IN ('low', 'medium', 'high', 'critical')),
    monthly_cost_usd NUMERIC(12, 2) NOT NULL,
    cost_bug_found  BOOLEAN NOT NULL DEFAULT FALSE,
    bug_summary     TEXT NOT NULL,
    architecture_summary TEXT NOT NULL,
    gemini_model    TEXT NOT NULL DEFAULT 'gemini-4-carbon',
    embedding       vector(768) NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Standard B-Tree indexes for fast filtered vector search
CREATE INDEX IF NOT EXISTS idx_arch_reviews_status ON architecture_reviews (status);
CREATE INDEX IF NOT EXISTS idx_arch_reviews_risk   ON architecture_reviews (risk_level);

-- Create AlloyDB SCaNN index when available, otherwise standard pgvector HNSW
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'alloydb_scann') THEN
        EXECUTE 'CREATE INDEX IF NOT EXISTS idx_arch_reviews_scann
                 ON architecture_reviews
                 USING scann (embedding cosine)
                 WITH (num_leaves = 10);';
    ELSE
        EXECUTE 'CREATE INDEX IF NOT EXISTS idx_arch_reviews_hnsw
                 ON architecture_reviews
                 USING hnsw (embedding vector_cosine_ops);';
    END IF;
END $$;
