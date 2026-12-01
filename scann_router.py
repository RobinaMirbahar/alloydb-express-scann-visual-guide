"""Query-Aware SCaNN Budget Router & Semantic Recall Evaluator.

Bridges 3 Google Research publications to production AlloyDB Express:
1. QBAT (Query Budget Autotuner for Clustering-based ANNS / SCaNN)
2. Filtered Vector Search: State-of-the-art and Research Opportunities
3. Semantic Recall for Vector Search
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ScannBudgetDecision:
    filter_selectivity: float
    total_leaves: int
    num_leaves_to_search: int
    strategy: str
    rationale: str


def choose_scann_leaves(
    filter_selectivity: float,
    total_leaves: int = 100,
    min_leaves: int = 4,
    max_leaves: int = 40,
) -> ScannBudgetDecision:
    """Dynamically pick `SET LOCAL scann.num_leaves_to_search` based on SQL WHERE selectivity.

    - High selectivity (>= 0.50, broad filter): probe fewer leaves for lowest latency.
    - Medium selectivity (0.10 - 0.50): scale leaves inversely with sqrt(selectivity).
    - Low selectivity (< 0.10, tight filter): expand leaf budget to prevent recall collapse.
    """
    sel = max(0.005, min(1.0, filter_selectivity))
    if sel >= 0.50:
        leaves = max(min_leaves, int(round(total_leaves * 0.06)))
        strategy = "fast_probe"
        rationale = f"Broad filter ({sel:.0%} selectivity): low leaf budget avoids wasted probes."
    elif sel >= 0.10:
        leaves = int(round(min_leaves / math.sqrt(sel)))
        strategy = "balanced_adaptive"
        rationale = f"Moderate filter ({sel:.0%} selectivity): inverse-sqrt scaling preserves Recall@K."
    else:
        leaves = int(round(min_leaves / math.sqrt(sel) * 1.15))
        strategy = "recall_guard"
        rationale = f"Tight filter ({sel:.1%} selectivity): expanded leaf budget guards against filtered recall drop."

    clamped = max(min_leaves, min(max_leaves, leaves))
    return ScannBudgetDecision(
        filter_selectivity=round(sel, 4),
        total_leaves=total_leaves,
        num_leaves_to_search=clamped,
        strategy=strategy,
        rationale=rationale,
    )


def compute_semantic_recall(
    retrieved_ids: list[str],
    semantically_relevant_ids: set[str],
) -> float:
    """Compute Semantic Recall@K: fraction of semantically relevant items retrieved."""
    if not semantically_relevant_ids:
        return 1.0
    hits = sum(1 for rid in retrieved_ids if rid in semantically_relevant_ids)
    return round(hits / len(semantically_relevant_ids), 4)
