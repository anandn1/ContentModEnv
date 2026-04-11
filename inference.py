#!/usr/bin/env python3
"""
Hackathon inference script for ContentModEnv.

Required env vars:
    API_BASE_URL      LLM endpoint  (default: https://router.huggingface.co/v1)
    MODEL_NAME        Model ID      (default: Qwen/Qwen2.5-72B-Instruct)
    HF_TOKEN          API key for the LLM endpoint
    LOCAL_IMAGE_NAME  Docker image name for the environment

Stdout format (required by hackathon harness):
    [START] task=<task> env=content_mod_env model=<model>
    [STEP]  step=<n> action=<str> reward=<0.00> done=<true|false> error=<msg|null>
    [END]   success=<true|false> steps=<n> score=<0.000> rewards=<r1,r2,...>
"""

import asyncio
import json
import os
import re
from typing import Optional

from openai import OpenAI
try:
    from openenv.core import GenericEnvClient
except ImportError:
    from openenv_core import GenericEnvClient  # openenv-core package

# ─── Environment config ────────────────────────────────────────────────────────

ENV_BASE_URL = os.getenv("ENV_BASE_URL", "http://localhost:8000")
LOCAL_IMAGE_NAME = os.getenv("LOCAL_IMAGE_NAME", "content-mod-env")
BENCHMARK = "content_mod_env"

# ─── LLM config ───────────────────────────────────────────────────────────────

API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")
API_KEY = os.getenv("HF_TOKEN") or os.getenv("API_KEY") or "ollama"

TASKS = ["easy_clear_cut", "medium_edge_cases", "hard_adversarial"]
SUCCESS_THRESHOLD = 0.5

# ─── LLM prompt ───────────────────────────────────────────────────────────────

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


def _build_slim_policy(policy_doc: list) -> str:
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
    text = re.sub(r"```(?:json)?", "", text).strip()
    start = text.find("{")
    if start == -1:
        raise ValueError(f"No JSON in response: {text[:200]}")
    depth = 0
    for i, ch in enumerate(text[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
    raise ValueError(f"Malformed JSON: {text[:200]}")


def _coerce_confidence(value) -> float:
    words = {"low": 0.25, "medium": 0.5, "moderate": 0.5, "high": 0.85, "very high": 0.95}
    if isinstance(value, str):
        v = value.strip().lower()
        if v in words:
            return words[v]
        try:
            return float(v)
        except ValueError:
            return 0.5
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return 0.5


# ─── Logging helpers ───────────────────────────────────────────────────────────

def log_start(task: str, model: str) -> None:
    print(f"[START] task={task} env={BENCHMARK} model={model}", flush=True)


def log_step(step: int, action: str, reward: float, done: bool, error: Optional[str]) -> None:
    error_val = error if error else "null"
    print(
        f"[STEP] step={step} action={action} reward={reward:.2f} done={str(done).lower()} error={error_val}",
        flush=True,
    )


def log_end(success: bool, steps: int, score: float, rewards: list) -> None:
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(
        f"[END] success={str(success).lower()} steps={steps} score={score:.3f} rewards={rewards_str}",
        flush=True,
    )


# ─── LLM inference ────────────────────────────────────────────────────────────

def _call_llm(client: OpenAI, system_prompt: str, user_msg: str) -> dict:
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ],
        temperature=0,
    )
    raw = response.choices[0].message.content or ""
    data = _extract_json(raw)
    data["confidence"] = _coerce_confidence(data.get("confidence", 0.5))
    return data


def _build_user_msg(obs: dict) -> str:
    meta = obs.get("content_metadata", {})
    context = obs.get("context", [])
    context_str = "\n".join(f"- {c}" for c in context) if context else "(none)"
    return (
        f"[{obs['content_type']}] {obs['content_text']}\n\n"
        f"Context: {context_str}\n"
        f"Account age: {meta.get('author_account_age_days', '?')}d  "
        f"Prior violations: {meta.get('author_previous_violations', '?')}  "
        f"Reports: {meta.get('report_count', '?')}"
    )


# ─── Episode runner ───────────────────────────────────────────────────────────

def run_episode(env: GenericEnvClient, client: OpenAI, task_id: str) -> None:
    log_start(task=task_id, model=MODEL_NAME)

    rewards: list[float] = []
    steps_taken = 0
    score = 0.0
    success = False
    error_msg: Optional[str] = None

    try:
        result = env.reset(task_id=task_id)
        obs = result.observation if hasattr(result, "observation") else result
        if isinstance(obs, dict):
            max_steps = obs.get("max_steps", 1)
            policy_doc = obs.get("policy_document", [])
        else:
            max_steps = getattr(obs, "max_steps", 1)
            policy_doc = getattr(obs, "policy_document", [])
            obs = obs.__dict__ if hasattr(obs, "__dict__") else {}

        system_prompt = _SYSTEM_PROMPT_TEMPLATE.format(policy=_build_slim_policy(policy_doc))
        done = getattr(result, "done", False)
        step = 0

        while not done and step < max_steps:
            step += 1
            user_msg = _build_user_msg(obs)

            action_dict: dict = {}
            try:
                action_dict = _call_llm(client, system_prompt, user_msg)
            except Exception as exc:
                error_msg = str(exc)
                action_dict = {
                    "decision": "no_violation",
                    "violated_rules": [],
                    "severity": "none",
                    "reasoning": "Inference error.",
                    "recommended_action": "approve",
                    "confidence": 0.0,
                }

            result = env.step(action_dict)
            reward = float(getattr(result, "reward", 0.0) or 0.0)
            done = bool(getattr(result, "done", True))
            next_obs = getattr(result, "observation", None)
            if next_obs is not None:
                obs = next_obs if isinstance(next_obs, dict) else (next_obs.__dict__ if hasattr(next_obs, "__dict__") else obs)

            rewards.append(reward)
            steps_taken = step

            action_str = action_dict.get("decision", "unknown")
            log_step(step=step, action=action_str, reward=reward, done=done, error=error_msg)
            error_msg = None

        score = sum(rewards) / len(rewards) if rewards else 0.0
        score = min(max(score, 0.0), 1.0)
        success = score >= SUCCESS_THRESHOLD

    except Exception as exc:
        error_msg = str(exc)
        log_step(step=steps_taken + 1, action="error", reward=0.0, done=True, error=error_msg)

    finally:
        log_end(success=success, steps=steps_taken, score=score, rewards=rewards)


# ─── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    llm_client = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)

    if LOCAL_IMAGE_NAME and LOCAL_IMAGE_NAME != "content-mod-env":
        env = GenericEnvClient.from_docker_image(LOCAL_IMAGE_NAME).sync()
    else:
        env = GenericEnvClient(base_url=ENV_BASE_URL).sync()

    with env:
        for task_id in TASKS:
            run_episode(env, llm_client, task_id)
            print(flush=True)


if __name__ == "__main__":
    main()
