If you're hardcoding a single static `scann.num_leaves_to_search` for every filtered vector query—and paying 24/7 for an idle vector DB—you're leaving both recall and FinOps savings on the table.

On the flip side, evaluating RAG only with raw distance `Recall@10` misses what actually matters: whether the retrieved rows semantically answer the user's question under tight SQL `WHERE` filters.

Inspired by 3 Google Research papers (**QBAT**, **Filtered Vector Search**, and **Semantic Recall**), I built a crisp Maarten-style Visual Guide for **#AlloyDBSprint** showing a 3-stage architecture on **AlloyDB Express & SCaNN**:

💡 Stage 1 — Zero-Lock-In Local Dev (Docker PostgreSQL + pgvector): Build your schema, run pytest, and validate queries locally. Flip a single `DATABASE_URL` to move to **AlloyDB Express** (PostgreSQL 18, 2-second spin-up, 50 free CUs/mo, $0 idle).

💡 Stage 2 — Query-Aware SCaNN Budgets (QBAT in SQL): Dynamically adjust `SET LOCAL scann.num_leaves_to_search` per query based on SQL `WHERE` filter selectivity (fast probe on broad filters, recall guard on tight filters).

💡 Stage 3 — SQL-Native Semantic Recall (AlloyDB AI Query Engine): Verify semantic relevance directly inside PostgreSQL with `ai.if()` and `ai.classify()`—no separate vector DB or Python ETL glue.

You get weekend-prototype speed without giving up research-grade filtered vector performance when it actually counts.

See my full Visual Guide ("A Visual Guide to Query-Aware Filtered Vector Search & Semantic Recall on AlloyDB Express & SCaNN") + open-source repo in the comments below.

How are you tuning filtered vector search and measuring semantic recall in production right now?

#AlloyDBSprint #GoogleCloud #AlloyDB #PostgreSQL #GoogleDeveloperExperts #VectorSearch #SCaNN #AgenticAI #Gemini
