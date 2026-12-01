-- AlloyDB Express (PostgreSQL 18) + AlloyDB AI Query Engine
-- SQL-Native FinOps & Architecture Risk Triage (Zero Python ETL Required)

-- 1. Semantic filter: find architectures with high billing-math risk using ai.if()
SELECT
    review_code,
    project_name,
    monthly_cost_usd,
    bug_summary
FROM architecture_reviews
WHERE ai.if(
    prompt => 'Does this architecture review describe a billing multiplier or unit-conversion cost bug? ' || bug_summary
)
ORDER BY monthly_cost_usd DESC;

-- 2. Classify every stored blueprint into a governance category using ai.classify()
SELECT
    review_code,
    project_name,
    ai.classify(
        content => architecture_summary || ' | ' || bug_summary,
        categories => ARRAY['FinOps_Anomaly', 'Vector_Scale_Ready', 'Security_Compliant', 'Over_Provisioned']
    ) AS governance_tag
FROM architecture_reviews;

-- 3. Filtered AlloyDB SCaNN vector retrieval (sub-15ms precedent lookup)
SET scann.num_leaves_to_search = 5;

SELECT
    review_code,
    project_name,
    status,
    risk_level,
    monthly_cost_usd,
    bug_summary
FROM architecture_reviews
WHERE status = 'rejected'
ORDER BY embedding <=> (SELECT embedding FROM architecture_reviews WHERE review_code = 'ARB-2026-001')
LIMIT 3;
