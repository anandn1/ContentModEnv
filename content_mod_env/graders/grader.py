from content_mod_env.graders.scoring import (
    compute_penalties,
    score_action,
    score_decision,
    score_reasoning,
    score_rules,
    score_severity,
)
from content_mod_env.models import GroundTruth, ModAction
from content_mod_env.policies.policy_registry import POLICY_BY_ID

# Scoring weights per task
TASK_WEIGHTS: dict[str, dict[str, float]] = {
    "easy_clear_cut": {
        "decision": 0.40,
        "rules": 0.25,
        "severity": 0.20,
        "reasoning": 0.00,
        "action": 0.15,
    },
    "medium_edge_cases": {
        "decision": 0.20,
        "rules": 0.30,
        "severity": 0.20,
        "reasoning": 0.20,
        "action": 0.10,
    },
    "hard_adversarial": {
        "decision": 0.25,
        "rules": 0.25,
        "severity": 0.15,
        "reasoning": 0.25,
        "action": 0.10,
    },
}

_VALID_RULE_IDS: set[str] = set(POLICY_BY_ID.keys())


class TaskGrader:
    """Deterministic grader — no randomness, no LLM calls."""

    def grade(self, task_id: str, action: ModAction, ground_truth: GroundTruth) -> float:
        """Return a score in [0.0, 1.0] for a single action against a ground truth."""
        weights = TASK_WEIGHTS.get(task_id, TASK_WEIGHTS["easy_clear_cut"])

        score = 0.0
        score += score_decision(action.decision, ground_truth.decision, weights["decision"])
        score += score_rules(
            action.violated_rules,
            ground_truth.violated_rules,
            ground_truth.is_violation,
            weights["rules"],
        )
        score += score_severity(action.severity, ground_truth.severity, weights["severity"])
        score += score_reasoning(
            action.reasoning, ground_truth.reasoning_keywords, weights["reasoning"]
        )
        score += score_action(
            action.recommended_action, ground_truth.recommended_action, weights["action"]
        )
        score += compute_penalties(action, ground_truth, _VALID_RULE_IDS)

        return max(0.0, min(1.0, score))

    def grade_episode(
        self,
        task_id: str,
        actions: list[ModAction],
        ground_truths: list[GroundTruth],
    ) -> float:
        """Return mean score across all steps in an episode."""
        if not actions:
            return 0.0
        pairs = zip(actions, ground_truths)
        scores = [self.grade(task_id, a, gt) for a, gt in pairs]
        return sum(scores) / len(scores)
