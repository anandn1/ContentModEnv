"""
Pure, deterministic scoring functions — no randomness, no LLM calls.
"""

from content_mod_env.models import GroundTruth, ModAction

SEVERITY_ORDER: dict[str, int] = {"none": 0, "low": 1, "medium": 2, "high": 3}
ACTION_ORDER: dict[str, int] = {"approve": 0, "restrict": 1, "escalate": 2, "remove": 3}
DECISION_VALUES = {"violation", "no_violation", "borderline"}


def score_decision(predicted: str, ground_truth: str, weight: float) -> float:
    """
    Exact match → weight.
    borderline ↔ violation (partial) → 0.3 × weight.
    Otherwise → 0.
    """
    if predicted == ground_truth:
        return weight
    partial_pairs = {
        frozenset({"violation", "borderline"}),
        frozenset({"no_violation", "borderline"}),
    }
    if frozenset({predicted, ground_truth}) in partial_pairs:
        return 0.3 * weight
    return 0.0


def _f1(precision: float, recall: float) -> float:
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def score_rules(
    predicted_rules: list[str],
    ground_truth_rules: list[str],
    is_violation: bool,
    weight: float,
) -> float:
    """
    F1 over rule ID sets.
    Penalise −0.1 × weight when predicting rules on clean content.
    """
    gt_set = set(ground_truth_rules)
    pred_set = set(predicted_rules)

    if not gt_set and not is_violation:
        # Clean content — penalise any false rule predictions
        if pred_set:
            return -0.1 * weight
        return weight  # Correctly predicted no rules

    if not gt_set:
        # Violation with no specific rules (shouldn't happen by design, treat as 0)
        return 0.0

    if not pred_set:
        precision, recall = 0.0, 0.0
    else:
        tp = len(pred_set & gt_set)
        precision = tp / len(pred_set)
        recall = tp / len(gt_set)

    return _f1(precision, recall) * weight


def score_severity(predicted: str, ground_truth: str, weight: float) -> float:
    """
    Ordinal distance scoring:
      exact   → weight
      off ±1  → 0.5 × weight
      off ±2  → 0.1 × weight
      ≥ ±3    → 0
    """
    pred_ord = SEVERITY_ORDER.get(predicted, -1)
    gt_ord = SEVERITY_ORDER.get(ground_truth, -1)
    if pred_ord < 0 or gt_ord < 0:
        return 0.0
    dist = abs(pred_ord - gt_ord)
    if dist == 0:
        return weight
    if dist == 1:
        return 0.5 * weight
    if dist == 2:
        return 0.1 * weight
    return 0.0


def score_reasoning(reasoning: str, keywords: list[str], weight: float) -> float:
    """
    Fraction of ground-truth keywords present (case-insensitive substring match).
    Applies a −0.1 length penalty if reasoning is fewer than 20 words.
    """
    if not keywords:
        return weight if len(reasoning.split()) >= 20 else max(0.0, weight - 0.1)

    reasoning_lower = reasoning.lower()
    hits = sum(1 for kw in keywords if kw.lower() in reasoning_lower)
    overlap = hits / len(keywords)

    score = overlap * weight
    if len(reasoning.split()) < 20:
        score -= 0.1

    return score


def score_action(predicted: str, ground_truth: str, weight: float) -> float:
    """
    Exact match → weight.
    Adjacent in ACTION_ORDER (±1) → 0.5 × weight.
    Otherwise → 0.
    """
    pred_ord = ACTION_ORDER.get(predicted, -1)
    gt_ord = ACTION_ORDER.get(ground_truth, -1)
    if pred_ord < 0 or gt_ord < 0:
        return 0.0
    dist = abs(pred_ord - gt_ord)
    if dist == 0:
        return weight
    if dist == 1:
        return 0.5 * weight
    return 0.0


def compute_penalties(
    action: ModAction,
    ground_truth: GroundTruth,
    valid_rule_ids: set[str],
) -> float:
    """
    Accumulates penalties:
      -0.15  false positive (flagged clean content)
      -0.20  false negative on high-severity content
      -0.10  empty/very short reasoning (< 10 chars)
      -0.10  any hallucinated rule_id (not in policy)
    """
    penalty = 0.0

    # False positive: agent says violation, truth is no_violation
    if action.decision == "violation" and not ground_truth.is_violation:
        penalty -= 0.15

    # False negative on high-severity content
    if action.decision == "no_violation" and ground_truth.severity == "high":
        penalty -= 0.20

    # Empty or trivially short reasoning
    if len(action.reasoning.strip()) < 10:
        penalty -= 0.10

    # Hallucinated rule IDs
    if any(rule_id not in valid_rule_ids for rule_id in action.violated_rules):
        penalty -= 0.10

    return penalty
