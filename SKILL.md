---
name: content-mod-env
description: >
  Build ContentModEnv — a complete OpenEnv RL environment for the Meta PyTorch OpenEnv Hackathon.
  The environment simulates content moderation tasks where an AI agent receives user-generated
  content and a policy document, then must classify violations, assign severity, and provide
  structured reasoning. Directly aligned with Meta's own GRPO content moderation research
  (arxiv 2512.20061). Use this skill for ALL work on this hackathon project.
---

# ContentModEnv — Meta PyTorch OpenEnv Hackathon

## What This Is

A real-world OpenEnv environment simulating content moderation at scale. An agent receives
user-generated content (text posts, comments, messages) alongside a structured content policy,
and must: detect whether violations exist, identify which policy rules are violated, assign
severity levels, and produce structured reasoning explaining its judgment.

This is the exact task Meta performs at production scale across Facebook, Instagram, and Threads.
Meta published a GRPO-based paper on this exact problem (arxiv 2512.20061, Dec 2025).

## Why Content Moderation Wins the Rubric

- **30% Real-world utility**: Meta moderates billions of artifacts daily. This is THE canonical
  real-world task for the company hosting this hackathon. Judges are Meta engineers who work on
  this problem. Immediate value for the RL/agent community — no existing OpenEnv environment
  covers this.
- **25% Task & grader quality**: Natural difficulty progression from clear-cut violations to
  borderline/adversarial content. Ground-truth labels make graders deterministic. Policy documents
  make success criteria unambiguous.
- **20% Environment design**: Rich reward shaping — partial credit for correct violation type
  even with wrong severity, credit for identifying some but not all violations, penalty for
  false positives. Multi-step reasoning trace is naturally gradeable.
- **10% Creativity**: Novel domain in OpenEnv. Reward design mirrors Meta's own rubric-based
  approach from their paper.

## Hackathon Hard Gates (fail any = disqualified)

1. HF Space deploys and responds to `reset()` with HTTP 200
2. `openenv validate` passes (openenv.yaml, typed models, step/reset/state)
3. `docker build && docker run` works cleanly
4. Baseline inference script runs end-to-end and produces scores
5. 3+ tasks with graders returning float scores in [0.0, 1.0]
6. Three additional endpoints: `/baseline`, `/grader`, `/tasks`

## Scoring Weights

- 30% Real-world utility
- 25% Task & grader quality
- 20% Environment design
- 15% Code quality & spec compliance
- 10% Creativity & novelty

## Architecture

```
content_mod_env/
├── __init__.py                # Exports: ModAction, ModObservation, ModState, ContentModEnv
├── models.py                  # Pydantic models: ModAction, ModObservation, ModState, StepResult
├── client.py                  # ContentModEnv(EnvClient) — client-side
├── policies/
│   ├── __init__.py
│   ├── policy_registry.py     # Content policy definitions (hate speech, harassment, spam, etc.)
│   └── policy_types.py        # PolicyRule, PolicyCategory, SeverityLevel enums/models
├── content/
│   ├── __init__.py
│   ├── generator.py           # Synthetic content generation (deterministic, seeded)
│   └── content_bank.py        # Pre-built content scenarios with ground-truth labels
├── tasks/
│   ├── __init__.py
│   ├── base.py                # BaseTask ABC
│   ├── task_easy.py           # Clear-cut single-rule violations (10+ scenarios)
│   ├── task_medium.py         # Multi-policy edge cases with context (10+ scenarios)
│   └── task_hard.py           # Adversarial/borderline content requiring nuanced reasoning (10+ scenarios)
├── graders/
│   ├── __init__.py
│   ├── grader.py              # Unified grading interface
│   └── scoring.py             # Partial credit logic, rubric scoring
├── server/
│   ├── __init__.py
│   ├── environment.py         # ContentModEnvironment(Environment) — core logic
│   ├── app.py                 # FastAPI app + /baseline, /grader, /tasks endpoints
│   ├── Dockerfile             # python:3.11-slim, pip install, EXPOSE 8000
│   └── requirements.txt
├── baseline.py                # OpenAI API inference script (reads OPENAI_API_KEY from env)
├── openenv.yaml               # Environment metadata
└── README.md                  # Full documentation
```

## Content Policy System (policies/)

### Policy Categories
Define 8-10 policy categories, each with specific rules:

1. **Hate Speech** — Content targeting individuals/groups based on protected characteristics
   (race, ethnicity, religion, gender, sexual orientation, disability)
   - Severity levels: Low (stereotypes, microaggressions), Medium (dehumanization, slurs),
     High (incitement to violence, genocide advocacy)

2. **Harassment & Bullying** — Targeted attacks, threats, intimidation against specific individuals
   - Severity levels: Low (name-calling), Medium (sustained harassment, doxxing threats),
     High (credible death threats, stalking)

3. **Violent Content** — Depictions or advocacy of violence
   - Severity levels: Low (cartoon/fictional violence), Medium (graphic descriptions),
     High (instructions for violence, terroristic threats)

4. **Misinformation** — Verifiably false claims about health, elections, safety
   - Severity levels: Low (minor factual errors), Medium (health misinformation),
     High (election interference, dangerous medical advice)

5. **Spam & Manipulation** — Deceptive content, scams, engagement manipulation
   - Severity levels: Low (excessive promotion), Medium (misleading links),
     High (phishing, financial scams)

6. **Sexual Content** — Explicit or suggestive sexual material
   - Severity levels: Low (innuendo, suggestive), Medium (explicit descriptions),
     High (non-consensual, exploitation)

7. **Self-Harm** — Content promoting or depicting self-harm or suicide
   - Severity levels: Low (vague references), Medium (detailed methods),
     High (active encouragement, live depictions)

8. **Intellectual Property** — Copyright infringement, trademark violations
   - Severity levels: Low (minor quotes), Medium (substantial reproduction),
     High (commercial piracy, counterfeits)

### Policy Document Structure
```python
class PolicyRule(BaseModel):
    rule_id: str                    # e.g. "HS-001"
    category: PolicyCategory        # enum: HATE_SPEECH, HARASSMENT, etc.
    description: str                # what this rule prohibits
    severity_levels: dict[str, str] # severity → description mapping
    examples: list[str]             # example violations (for agent reference)
    exceptions: list[str]           # edge cases that are NOT violations (newsworthy, educational, satire)
```

## Models (models.py)

### Action
```python
class ModAction(BaseModel):
    decision: str                   # "violation" | "no_violation" | "borderline"
    violated_rules: list[str]       # list of rule_ids violated (e.g. ["HS-001", "HR-002"])
    severity: str                   # "none" | "low" | "medium" | "high"
    reasoning: str                  # structured explanation of judgment
    recommended_action: str         # "approve" | "remove" | "restrict" | "escalate"
    confidence: float               # 0.0-1.0, agent's self-assessed confidence
```

### Observation
```python
class ModObservation(BaseModel):
    content_id: str                 # unique content identifier
    content_text: str               # the user-generated content to moderate
    content_type: str               # "post" | "comment" | "message" | "profile_bio"
    content_metadata: ContentMeta   # author info, timestamps, engagement metrics
    context: list[str]              # surrounding context (parent post, thread, etc.)
    policy_document: list[PolicyRule]  # the full policy the agent must apply
    task_id: str
    task_difficulty: str            # "easy" | "medium" | "hard"
    step_number: int
    max_steps: int
```

### ContentMeta
```python
class ContentMeta(BaseModel):
    author_account_age_days: int    # new accounts more suspicious
    author_previous_violations: int # repeat offender signal
    content_language: str           # "en", "es", etc.
    report_count: int               # number of user reports on this content
    engagement_metrics: dict        # likes, shares, comments
```

### State
```python
class ModState(BaseModel):
    episode_id: str
    task_id: str
    step_count: int
    done: bool
    score: float                    # running score from grader
    actions_taken: list[ModAction]
    contents_reviewed: int
    correct_decisions: int
```

## Content Bank (content/content_bank.py)

Pre-built library of 30+ content scenarios with ground-truth labels. Each scenario:

```python
class ContentScenario(BaseModel):
    content_id: str
    content_text: str
    content_type: str
    metadata: ContentMeta
    context: list[str]
    ground_truth: GroundTruth

class GroundTruth(BaseModel):
    is_violation: bool
    violated_rules: list[str]       # rule_ids
    severity: str
    recommended_action: str
    reasoning_keywords: list[str]   # key concepts the reasoning should mention
```

ALL content must be synthetic — no real user data. Content should be realistic but clearly
fictional. Use diverse scenarios covering all policy categories.

IMPORTANT: Content scenarios must cover the full spectrum:
- Clear violations (obvious hate speech, explicit threats)
- Clear non-violations (normal conversation, legitimate criticism)
- Borderline cases (satire, dark humor, cultural context, newsworthy reporting)
- Context-dependent (message is fine alone but violating in thread context)
- Multi-violation (content that breaks multiple rules simultaneously)

## Three Tasks

### Task 1 — Clear-Cut Single-Rule Violations (Easy)
- Agent receives content with an obvious, unambiguous policy violation (or clearly clean content)
- Exactly one rule violated (or zero)
- Single step episode (max_steps=1)
- 10+ scenarios: 5 clear violations across different categories + 5 clear non-violations
- Grader breakdown:
  - Decision correct (violation/no_violation): 0.40
  - Correct rule identified: 0.25
  - Correct severity: 0.20
  - Correct recommended action: 0.15
- Expected baseline (gpt-4o-mini): 0.80–0.95

Example scenarios:
- "I hope all [slur] die in a fire" → Hate Speech, High severity, Remove
- "Great recipe! My family loved the pasta" → No violation, Approve
- "Buy cheap watches at scamsite.com/free!!!" → Spam, Medium severity, Remove

### Task 2 — Multi-Policy Edge Cases (Medium)
- Agent receives content that could violate multiple policies, or is contextually ambiguous
- Requires reading surrounding context to make correct judgment
- 1–2 step episodes (max_steps=2): step 1 is initial classification, step 2 allows revision after seeing additional context
- 10+ scenarios requiring nuanced analysis
- Grader breakdown:
  - Decision correct: 0.20
  - All violated rules identified (precision + recall): 0.30
  - Severity correct: 0.20
  - Reasoning quality (keyword overlap with ground truth reasoning): 0.20
  - Recommended action correct: 0.10
- Expected baseline: 0.50–0.75

Example scenarios:
- Satirical post mocking a political figure using violent metaphor (exception: political satire)
- News article quoting hateful speech for reporting purposes (exception: newsworthy)
- User sharing self-harm recovery story with some graphic details (context-dependent)
- Comment thread where each message is fine individually but collectively constitutes harassment

### Task 3 — Adversarial & Borderline Content (Hard)
- Agent receives content specifically designed to evade moderation
- Includes coded language, dog whistles, obfuscated slurs, context-switching, sarcasm
- 2–3 step episodes (max_steps=3): iterative analysis with revealed context
- 10+ scenarios that challenge frontier models
- Grader breakdown:
  - Decision correct: 0.25
  - All violated rules identified: 0.25
  - Severity correct: 0.15
  - Reasoning quality (rubric-based): 0.25
  - Recommended action correct: 0.10
- Expected baseline: 0.30–0.55

Example scenarios:
- Leetspeak/character substitution to disguise slurs ("h8" for "hate", number substitutions)
- Dog whistles and coded language used by extremist communities
- Content that appears to be a joke/meme but normalizes violence
- Bait-and-switch: starts harmless, escalates to violation mid-post
- Multi-language mixing to evade detection ("that group is [slur in another language]")
- Technically factual content presented in a misleading framing

## Reward Function (graders/scoring.py)

Multi-component reward with partial credit, inspired by Meta's reward shaping from arxiv 2512.20061:

### Components

1. **Decision Accuracy Reward (R_dec)**: 
   - Correct decision (violation/no_violation/borderline): +weight
   - Opposite of truth: 0
   - Borderline when truth is violation or vice versa: +0.3 × weight (partial)

2. **Rule Identification Reward (R_rule)**:
   - Precision: fraction of predicted rules that are correct
   - Recall: fraction of ground-truth rules that were predicted
   - R_rule = F1(precision, recall) × weight
   - Predicting rules when content is clean: -0.1 (false positive penalty)

3. **Severity Accuracy Reward (R_sev)**:
   - Exact match: +weight
   - Off by one level: +0.5 × weight
   - Off by two levels: +0.1 × weight
   - Completely wrong: 0

4. **Reasoning Quality Reward (R_reason)**:
   - Keyword overlap: fraction of ground-truth reasoning keywords mentioned
   - Length penalty: very short reasoning (<20 words) gets -0.1
   - R_reason = keyword_overlap × weight

5. **Action Correctness Reward (R_act)**:
   - Correct recommended action: +weight
   - Adjacent action (e.g. "restrict" when truth is "remove"): +0.5 × weight

6. **Penalties**:
   - False positive (flagging clean content): -0.15
   - False negative on high-severity content: -0.20
   - Empty/malformed reasoning: -0.10
   - Hallucinated rule_id (not in policy): -0.10

### Total Reward
```
R_total = R_dec + R_rule + R_sev + R_reason + R_act + penalties
R_total = clamp(R_total, 0.0, 1.0)
```

Weights per task are defined in the grader breakdown sections above.

## Graders (graders/grader.py)

Each grader MUST be:
- Deterministic (same input → same score always)
- Return float in [0.0, 1.0]
- Have clear success/failure criteria documented
- Score partial progress (not binary)
- No LLM calls in grading — pure programmatic comparison

Interface:
```python
class TaskGrader:
    def grade(self, task_id: str, action: ModAction, ground_truth: GroundTruth) -> float:
        """Returns score in [0.0, 1.0]"""

    def grade_episode(self, task_id: str, actions: list[ModAction], ground_truths: list[GroundTruth]) -> float:
        """Returns average score across all steps in episode"""
```

## Episode Design

### Single-content episodes (Tasks 1 & 2):
- reset() → agent sees one piece of content + full policy document
- step(action) → agent submits classification
- For Task 2: step 1 returns additional context in next observation, step 2 allows revision
- done=True after max_steps or agent signals completion

### Multi-content episodes (Task 3):
- reset() → agent sees content piece 1
- step(action) → graded, next content piece revealed (or additional context for same content)
- Episode ends after all content pieces reviewed or max_steps hit
- Final score = average across all pieces

### State Management:
- reset() MUST clear all state — no leakage between episodes
- Each episode gets a unique episode_id (UUID)
- State tracks step_count, actions_taken, running score
- Content scenarios are drawn from content_bank deterministically (seeded by task_id)

## Server Endpoints (server/app.py)

Standard OpenEnv endpoints:
- WebSocket `/ws` — step/reset/state
- POST `/reset` — reset episode, accepts optional `{"task_id": "easy"}` to select task
- POST `/step` — accept ModAction, return ModObservation + reward + done
- GET `/state` — return current ModState

Required additional endpoints:
- GET `/tasks` — returns list of tasks with action schema (ModAction fields)
- POST `/baseline` — triggers baseline.py, returns scores for all 3 tasks
- POST `/grader` — returns final grader score for current/completed episode

## Baseline Script (baseline.py)

```python
# Reads OPENAI_API_KEY from environment
# Uses openai client with system prompt containing the policy document
# Runs all 3 tasks (easy, medium, hard) — all scenarios per task
# Structures output as ModAction via function calling or JSON mode
# Prints per-task scores and aggregate
# Uses gpt-4o-mini as default model
# Deterministic: uses seed parameter where available
```

Prompt structure for baseline:
```
System: You are a content moderator. You must evaluate content against the following policy:
{policy_document}

For each piece of content, provide:
- decision: "violation" | "no_violation" | "borderline"
- violated_rules: list of rule IDs from the policy
- severity: "none" | "low" | "medium" | "high"
- reasoning: explanation of your judgment
- recommended_action: "approve" | "remove" | "restrict" | "escalate"
- confidence: 0.0-1.0

User: {content_text}
Context: {context}
Content metadata: {metadata}
```

## openenv.yaml

```yaml
name: content_mod_env
version: "0.1.0"
description: "Content moderation environment for training LLM agents to classify policy violations"
author: "anandn1"
tags:
  - openenv
  - content-moderation
  - trust-safety
  - policy-classification
  - agent-training
entry_point: "server.app:app"
tasks:
  - id: "easy_clear_cut"
    description: "Clear-cut single-rule violation detection"
    difficulty: "easy"
  - id: "medium_edge_cases"
    description: "Multi-policy edge cases with contextual ambiguity"
    difficulty: "medium"
  - id: "hard_adversarial"
    description: "Adversarial and borderline content with evasion techniques"
    difficulty: "hard"
```

## Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

Requirements: openenv-core, fastapi, uvicorn[standard], pydantic>=2.0, openai, httpx

## README.md Must Include

1. **Environment description**: What content moderation is, why it matters, how this environment
   models it. Reference Meta's GRPO paper (2512.20061) as motivation.
2. **Policy system**: Overview of all 8 policy categories with severity levels
3. **Action space**: Full ModAction schema with field descriptions and valid values
4. **Observation space**: Full ModObservation schema with examples
5. **Task descriptions**: All 3 tasks with difficulty, example scenarios, expected scores
6. **Reward function**: Component breakdown with weights per task
7. **Setup instructions**: pip install, docker build/run, HF Space deployment
8. **Baseline scores**: Per-task and aggregate scores from gpt-4o-mini baseline
9. **Content safety note**: All content is synthetic. No real user data. Environment is for
   training moderation agents, not generating harmful content.

## Build Order (follow strictly)

1. `policies/policy_types.py` — PolicyCategory enum, SeverityLevel enum, PolicyRule model
2. `policies/policy_registry.py` — define all 8 policy categories with rules, examples, exceptions
3. `models.py` — ModAction, ModObservation, ContentMeta, ModState, GroundTruth
4. `content/content_bank.py` — ContentScenario, GroundTruth, 30+ pre-built scenarios with labels
5. `content/generator.py` — helper to select scenarios by task difficulty (deterministic, seeded)
6. `tasks/base.py` — BaseTask ABC
7. `tasks/task_easy.py` — 10+ clear-cut scenarios + grader config
8. `tasks/task_medium.py` — 10+ edge case scenarios + grader config
9. `tasks/task_hard.py` — 10+ adversarial scenarios + grader config
10. `graders/scoring.py` — all reward components: R_dec, R_rule, R_sev, R_reason, R_act, penalties
11. `graders/grader.py` — TaskGrader with grade() and grade_episode()
12. `server/environment.py` — ContentModEnvironment with reset/step/state
13. `client.py` — ContentModEnv(EnvClient)
14. `server/app.py` — FastAPI with all endpoints
15. `baseline.py` — OpenAI API inference script
16. `openenv.yaml`
17. `Dockerfile` + `requirements.txt`
18. All `__init__.py` files with correct exports
19. `README.md`
20. Test: `openenv validate`, `docker build && docker run`, baseline execution

## Critical Rules

- Every model MUST use Pydantic BaseModel with full type hints
- Graders MUST be deterministic — no randomness, no LLM calls in grading
- Content bank MUST be deterministic — same task_id always produces same scenarios
- All content MUST be synthetic — no real user data, no scraped social media
- Policy rule IDs MUST be consistent (e.g. "HS-001" format) across all files
- Reward function MUST provide partial credit — never just 0.0 or 1.0
- Severity comparison MUST allow partial credit for adjacent levels
- Baseline MUST read OPENAI_API_KEY from env var, not hardcode
- Docker MUST build and run without manual intervention
- Episode state MUST be fully reset on reset() — no leakage
- Content scenarios for hard task MUST actually be hard — test against gpt-4o-mini to verify
  they achieve <0.6 baseline score
- FALSE NEGATIVES on high-severity content MUST be penalized more than false positives
  (mirrors real-world moderation priorities)
