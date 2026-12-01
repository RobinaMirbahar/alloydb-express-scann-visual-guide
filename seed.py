"""Seed AlloyDB Express (or local PostgreSQL) with initial architecture review precedents."""

from __future__ import annotations

import os
from pathlib import Path
import psycopg

from core import SEED_REVIEWS, deterministic_embedding


def main() -> None:
    dsn = os.getenv("DATABASE_URL", "").strip()
    if not dsn:
        raise SystemExit("Set DATABASE_URL to your local PostgreSQL or AlloyDB Express connection string.")

    init_sql = (Path(__file__).resolve().parent / "sql" / "init.sql").read_text(encoding="utf-8")
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(init_sql)
            for row in SEED_REVIEWS:
                text = f"{row['project_name']} {row['cloud_pattern']} {row['bug_summary']} {row['architecture_summary']}"
                emb = deterministic_embedding(text)
                vec_str = "[" + ",".join(f"{v:.6f}" for v in emb) + "]"
                cur.execute(
                    """
                    INSERT INTO architecture_reviews (
                        review_code, project_name, cloud_pattern, status, risk_level,
                        monthly_cost_usd, cost_bug_found, bug_summary, architecture_summary, embedding
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
                    ON CONFLICT (review_code) DO NOTHING;
                    """,
                    (
                        row["review_code"],
                        row["project_name"],
                        row["cloud_pattern"],
                        row["status"],
                        row["risk_level"],
                        row["monthly_cost_usd"],
                        row["cost_bug_found"],
                        row["bug_summary"],
                        row["architecture_summary"],
                        vec_str,
                    ),
                )
        conn.commit()
    print(f"Seeded {len(SEED_REVIEWS)} architecture reviews into PostgreSQL / AlloyDB Express.")


if __name__ == "__main__":
    main()
