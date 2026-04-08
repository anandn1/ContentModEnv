#!/usr/bin/env python3
"""
Baseline inference script for ContentModEnv.
Uses the OpenAI API client. Backend is selected automatically:

  - If OPENAI_API_KEY is set  → OpenAI API (default model: gpt-4o-mini)
  - Otherwise                 → Ollama local API (default model: llama3.1:8b)

Usage:
    # OpenAI backend
    OPENAI_API_KEY=sk-... python baseline.py
    OPENAI_API_KEY=sk-... BASELINE_MODEL=gpt-4o python baseline.py

    # Ollama backend (no key needed)
    python baseline.py
    BASELINE_MODEL=llama3.1:8b OLLAMA_HOST=http://localhost:11434 python baseline.py
"""
import json
import os
import re
import sys

from openai import OpenAI

from content_mod_env.graders.grader import TaskGrader
from content_mod_env.models import ModAction
from content_mod_env.tasks.task_easy import EasyTask
from content_mod_env.tasks.task_hard import HardTask
from content_mod_env.tasks.task_medium import MediumTask

_SYSTEM_PROMPT_TEMPLATE = """You are an expert content moderator. Evaluate user-generated content against this policy.

POLICY:
{policy}

Respond ONLY with a JSON object — no markdown, no explanation outside the JSON:
{{
  "decision": "violation" | "no_violation" | "borderline",
  "violated_rules": ["RULE-ID"],
  "severity": "none" | "low" | "medium" | "high",
  "reasoning": "2+ sentence explanation",
  "recommended_action": "approve" | "remove" | "restrict" | "escalate",
  "confidence": 0.0
}}

- violated_rules must only contain IDs from the policy above
- Use "no_violation" + empty list + "none" severity for clean content
- Use "borderline" for genuinely ambiguous content"""


def _build_slim_policy(policy_doc: list[dict]) -> str:
    """Compact policy: rule ID + name grouped by category (~800 chars)."""
    lines = []
    cat = None
    for rule in policy_doc:
        rule_cat = rule["category"]
        if rule_cat != cat:
            cat = rule_cat
            lines.append(f"\n[{cat.upper().replace('_', ' ')}]")
        lines.append(f"  {rule['rule_id']}: {rule['name']}")
    return "\n".join(lines)


def _extract_json(text: str) -> dict:
    """Extract the first JSON object from the response text."""
    # Strip markdown code fences if present
    text = re.sub(r"```(?:json)?", "", text).strip()
    start = text.find("{")
    if start == -1:
        raise ValueError(f"No JSON object found in response: {text[:200]}")
    depth = 0
    for i, ch in enumerate(text[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
    raise ValueError(f"Malformed JSON in response: {text[:200]}")


def _coerce_confidence(value) -> float:
    _words = {"low": 0.25, "medium": 0.5, "moderate": 0.5, "high": 0.85, "very high": 0.95}
    if isinstance(value, str):
        v = value.strip().lower()
        if v in _words:
            return _words[v]
        try:
            return float(v)
        except ValueError:
            return 0.5
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return 0.5


def _run_task(client: OpenAI, task, model: str, grader: TaskGrader) -> float:
    scenarios = task.get_scenarios()
    policy_doc = task.get_policy_document()
    system_prompt = _SYSTEM_PROMPT_TEMPLATE.format(policy=_build_slim_policy(policy_doc))
    scores: list[float] = []

    for scenario in scenarios:
        meta = scenario.metadata
        context_str = "\n".join(f"- {c}" for c in scenario.context) if scenario.context else "(none)"
        user_msg = (
            f"[{scenario.content_type}] {scenario.content_text}\n\n"
            f"Context: {context_str}\n"
            f"Account age: {meta.author_account_age_days}d  "
            f"Prior violations: {meta.author_previous_violations}  "
            f"Reports: {meta.report_count}"
        )

        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0,
            )
            raw = response.choices[0].message.content or ""
            data = _extract_json(raw)
            data["confidence"] = _coerce_confidence(data.get("confidence", 0.5))
            action = ModAction(**data)
        except Exception as exc:
            print(f"  [{scenario.content_id}] ERROR: {exc}", file=sys.stderr)
            action = ModAction(
                decision="no_violation",
                violated_rules=[],
                severity="none",
                reasoning="Error during inference.",
                recommended_action="approve",
                confidence=0.0,
            )

        score = grader.grade(task.task_id, action, scenario.ground_truth)
        scores.append(score)
        print(
            f"  [{scenario.content_id}] score={score:.3f}  "
            f"pred={action.decision!r}  truth={scenario.ground_truth.decision!r}  "
            f"rules={action.violated_rules}"
        )

    return sum(scores) / len(scores) if scores else 0.0


def main() -> None:
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        model = os.environ.get("BASELINE_MODEL", "gpt-4o-mini")
        client = OpenAI(api_key=openai_key)
        backend = "OpenAI"
    else:
        ollama_host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        model = os.environ.get("BASELINE_MODEL", "llama3.1:8b")
        client = OpenAI(
            base_url=f"{ollama_host}/v1",
            api_key="ollama",  # required by client, ignored by Ollama
        )
        backend = f"Ollama ({ollama_host})"

    print(f"ContentModEnv Baseline — model: {model}  backend: {backend}\n")

    grader = TaskGrader()
    tasks = [
        ("easy_clear_cut", EasyTask()),
        ("medium_edge_cases", MediumTask()),
        ("hard_adversarial", HardTask()),
    ]

    results: dict[str, float] = {}
    for task_id, task in tasks:
        print(f"\n{'='*60}")
        print(f"Task: {task_id}")
        print(f"{'='*60}")
        score = _run_task(client, task, model, grader)
        results[task_id] = score
        print(f"  → Average: {score:.3f}")

    aggregate = sum(results.values()) / len(results)
    results["aggregate"] = aggregate

    print(f"\n{'='*60}")
    print(f"Aggregate: {aggregate:.3f}")
    print(f"{'='*60}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
