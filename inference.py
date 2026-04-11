#!/usr/bin/env python3
"""
Hackathon inference script for ContentModEnv.

Required env vars:
    API_BASE_URL      LLM endpoint  (default: https://router.huggingface.co/v1)
    MODEL_NAME        Model ID      (default: Qwen/Qwen2.5-72B-Instruct)
    HF_TOKEN          API key for the LLM endpoint
    LOCAL_IMAGE_NAME  Docker image name for the environment (optional)
    ENV_BASE_URL      Override environment URL (default: http://localhost:8000)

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

# ─── Config ───────────────────────────────────────────────────────────────────

ENV_BASE_URL = os.getenv("ENV_BASE_URL", "http://localhost:8000")
LOCAL_IMAGE_NAME = os.getenv("LOCAL_IMAGE_NAME", "")
BENCHMARK = "content_mod_env"

API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")
API_KEY = os.getenv("HF_TOKEN") or os.getenv("API_KEY") or "ollama"

TASKS = ["easy_clear_cut", "medium_edge_cases", "hard_adversarial"]
SUCCESS_THRESHOLD = 0.5

# ─── LLM prompt ───────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are an expert content moderator. Evaluate user-generated content against this policy.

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


def _slim_policy(policy_doc: list) -> str:
    lines, cat = [], None
    for rule in policy_doc:
        c = rule.get("category", "")
        if c != cat:
            cat = c
            lines.append(f"\n[{c.upper().replace('_', ' ')}]")
        lines.append(f"  {rule['rule_id']}: {rule['name']}")
    return "\n".join(lines)


def _extract_json(text: str) -> dict:
    text = re.sub(r"```(?:json)?", "", text).strip()
    start = text.find("{")
    if start == -1:
        raise ValueError(f"No JSON in response: {text[:200]}")
    depth = 0
    for i, ch in enumerate(text[start:], start):
        depth += ch == "{" or -(ch == "}")
        if depth == 0:
            return json.loads(text[start : i + 1])
    raise ValueError(f"Malformed JSON: {text[:200]}")


def _coerce_confidence(value) -> float:
    words = {"low": 0.25, "medium": 0.5, "moderate": 0.5, "high": 0.85}
    if isinstance(value, str):
        v = value.strip().lower()
        return words.get(v, 0.5)
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return 0.5


# ─── Logging ──────────────────────────────────────────────────────────────────

def log_start(task: str) -> None:
    print(f"[START] task={task} env={BENCHMARK} model={MODEL_NAME}", flush=True)

def log_step(step: int, action: str, reward: float, done: bool, error: Optional[str]) -> None:
    print(
        f"[STEP] step={step} action={action} reward={reward:.2f} "
        f"done={str(done).lower()} error={error or 'null'}",
        flush=True,
    )

def log_end(success: bool, steps: int, score: float, rewards: list) -> None:
    print(
        f"[END] success={str(success).lower()} steps={steps} "
        f"score={score:.3f} rewards={','.join(f'{r:.2f}' for r in rewards)}",
        flush=True,
    )


# ─── LLM call (sync OpenAI client, safe to call inside async) ─────────────────

def _call_llm(client: OpenAI, system_prompt: str, user_msg: str) -> dict:
    resp = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ],
        temperature=0,
    )
    raw = resp.choices[0].message.content or ""
    data = _extract_json(raw)
    data["confidence"] = _coerce_confidence(data.get("confidence", 0.5))
    return data


def _build_user_msg(obs: dict) -> str:
    meta = obs.get("content_metadata", {})
    ctx = obs.get("context", [])
    ctx_str = "\n".join(f"- {c}" for c in ctx) if ctx else "(none)"
    return (
        f"[{obs.get('content_type', 'post')}] {obs.get('content_text', '')}\n\n"
        f"Context: {ctx_str}\n"
        f"Account age: {meta.get('author_account_age_days', '?')}d  "
        f"Prior violations: {meta.get('author_previous_violations', '?')}  "
        f"Reports: {meta.get('report_count', '?')}"
    )


# ─── Episode (fully async) ────────────────────────────────────────────────────

async def run_episode(env: GenericEnvClient, llm: OpenAI, task_id: str) -> None:
    log_start(task=task_id)

    rewards: list[float] = []
    steps_taken = 0
    score = 0.0
    success = False
    error_msg: Optional[str] = None

    try:
        result = await env.reset(task_id=task_id)
        obs: dict = result.observation or {}
        max_steps: int = obs.get("max_steps", 1)
        policy_doc: list = obs.get("policy_document", [])
        system_prompt = _SYSTEM_PROMPT.format(policy=_slim_policy(policy_doc))
        done = result.done

        step = 0
        while not done and step < max_steps:
            step += 1
            action_dict: dict = {}
            try:
                action_dict = _call_llm(llm, system_prompt, _build_user_msg(obs))
            except Exception as exc:
                error_msg = str(exc)
                action_dict = {
                    "decision": "no_violation", "violated_rules": [],
                    "severity": "none", "reasoning": "Inference error.",
                    "recommended_action": "approve", "confidence": 0.0,
                }

            result = await env.step(action_dict)
            reward = float(result.reward or 0.0)
            done = result.done
            obs = result.observation or obs

            rewards.append(reward)
            steps_taken = step
            log_step(step, action_dict.get("decision", "unknown"), reward, done, error_msg)
            error_msg = None

        score = min(max(sum(rewards) / len(rewards), 0.0), 1.0) if rewards else 0.0
        success = score >= SUCCESS_THRESHOLD

    except Exception as exc:
        error_msg = str(exc)
        log_step(steps_taken + 1, "error", 0.0, True, error_msg)

    finally:
        log_end(success, steps_taken, score, rewards)


# ─── Main ─────────────────────────────────────────────────────────────────────

async def main() -> None:
    llm = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)

    if LOCAL_IMAGE_NAME:
        env = await GenericEnvClient.from_docker_image(LOCAL_IMAGE_NAME)
    else:
        env = GenericEnvClient(base_url=ENV_BASE_URL)
        await env.connect()

    try:
        async with env:
            for task_id in TASKS:
                await run_episode(env, llm, task_id)
                print(flush=True)
    except TypeError:
        # Some versions don't support async context manager after manual connect
        for task_id in TASKS:
            await run_episode(env, llm, task_id)
            print(flush=True)
        await env.close()


if __name__ == "__main__":
    asyncio.run(main())
