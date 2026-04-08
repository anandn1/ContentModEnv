# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**ContentModEnv** — an OpenEnv RL environment for the Meta PyTorch OpenEnv Hackathon. An agent receives user-generated content and a structured policy document, then classifies violations, assigns severity, and provides structured reasoning. Inspired by Meta's GRPO paper on content moderation (arxiv 2512.20061).

The full specification lives in `SKILL.md`. Read it before implementing anything.

## Commands

```bash
# Run the server
uvicorn server.app:app --host 0.0.0.0 --port 8000 --reload

# Docker build & run
docker build -t content-mod-env .
docker run -p 8000:8000 content-mod-env

# Validate against OpenEnv spec
openenv validate

# Run baseline inference (uses Ollama — no API key needed)
python baseline.py
# Override model or host
BASELINE_MODEL=llama3.1:8b OLLAMA_HOST=http://localhost:11434 python baseline.py
```

## Build Order

Implement files in this exact order (each depends on the previous):

1. `policies/policy_types.py` — `PolicyCategory`, `SeverityLevel` enums, `PolicyRule` model
2. `policies/policy_registry.py` — all 8 policy categories with rules, examples, exceptions
3. `models.py` — `ModAction`, `ModObservation`, `ContentMeta`, `ModState`, `GroundTruth`
4. `content/content_bank.py` — 30+ `ContentScenario` with ground-truth labels
5. `content/generator.py` — deterministic scenario selection seeded by `task_id`
6. `tasks/base.py` → `task_easy.py` → `task_medium.py` → `task_hard.py`
7. `graders/scoring.py` — reward components; `graders/grader.py` — `TaskGrader` interface
8. `server/environment.py` — `ContentModEnvironment` with reset/step/state
9. `client.py`, `server/app.py`, `baseline.py`, `openenv.yaml`, `Dockerfile`

## Architecture

### Data Flow
```
reset(task_id) → ModObservation (content + policy_document)
step(ModAction) → ModObservation + reward (float) + done (bool)
```

### Key Models (`models.py`)
- **`ModAction`**: `decision` (violation/no_violation/borderline), `violated_rules` (list of rule IDs like "HS-001"), `severity`, `reasoning`, `recommended_action`, `confidence`
- **`ModObservation`**: `content_text`, `content_type`, `content_metadata` (ContentMeta), `context` (surrounding thread), `policy_document` (list[PolicyRule]), `task_id`, `step_number`, `max_steps`
- **`ModState`**: `episode_id`, `task_id`, `step_count`, `done`, `score`, `actions_taken`

### Policy System (`policies/`)
8 categories with rule IDs formatted as `{ABBREV}-{NNN}` (e.g., `HS-001` for Hate Speech): Hate Speech, Harassment & Bullying, Violent Content, Misinformation, Spam & Manipulation, Sexual Content, Self-Harm, Intellectual Property. Each rule has `severity_levels`, `examples`, and `exceptions` (satire, newsworthy, educational).

### Tasks
| Task | Scenarios | max_steps | Expected baseline |
|------|-----------|-----------|-------------------|
| easy | 10+ clear single-rule violations | 1 | 0.80–0.95 |
| medium | 10+ multi-policy edge cases, context-dependent | 2 | 0.50–0.75 |
| hard | 10+ adversarial (coded language, dog whistles, evasion) | 3 | 0.30–0.55 |

Hard task scenarios **must** be verified to achieve <0.6 baseline against gpt-4o-mini.

### Reward Function (`graders/scoring.py`)
```
R_total = clamp(R_dec + R_rule + R_sev + R_reason + R_act + penalties, 0.0, 1.0)
```
- `R_dec`: decision accuracy (partial credit: borderline when truth is violation = +0.3×weight)
- `R_rule`: F1(precision, recall) over violated rule IDs
- `R_sev`: exact match + partial for adjacent severity levels (off-by-one = +0.5×weight)
- `R_reason`: keyword overlap with ground-truth `reasoning_keywords`
- `R_act`: exact + adjacent action match
- Penalties: false positive −0.15, false negative on high severity −0.20, hallucinated rule_id −0.10

### Server Endpoints (`server/app.py`)
Standard: `POST /reset`, `POST /step`, `GET /state`, `WS /ws`
Required: `GET /tasks`, `POST /baseline`, `POST /grader`

## Critical Constraints

- All Pydantic models require full type hints
- Graders must be **fully deterministic** — no randomness, no LLM calls
- Content bank must be deterministic — same `task_id` → same scenarios (use seeded RNG)
- All content must be **synthetic** — no real user data
- Episode state must be fully cleared on `reset()` — no leakage between episodes
- False negatives on high-severity content must be penalized more than false positives

## Hackathon Hard Gates

Failure on any = disqualification:
1. HF Space responds to `reset()` with HTTP 200
2. `openenv validate` passes
3. `docker build && docker run` succeeds
4. Baseline runs end-to-end and produces scores for all 3 tasks
5. 3+ tasks with graders returning floats in [0.0, 1.0]
6. `/baseline`, `/grader`, `/tasks` endpoints exist and respond
