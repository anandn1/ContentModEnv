# ContentModEnv

An OpenEnv RL environment simulating content moderation at scale.
An agent receives user-generated content alongside a structured content policy and must detect violations, identify which rules are broken, assign severity, and provide structured reasoning.

This is the exact task Meta performs at production scale across Facebook, Instagram, and Threads.
Inspired by Meta's GRPO-based content moderation research: [arxiv 2512.20061](https://arxiv.org/abs/2512.20061).

---

## Setup

```bash
git clone <repo>
cd Content_Mod
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

---

## Running the Server

```bash
# Development (auto-reload)
uvicorn content_mod_env.server.app:app --host 0.0.0.0 --port 8000 --reload

# Docker
docker build -t content-mod-env .
docker run -p 8000:8000 content-mod-env
```

---

## Running the Baseline

Requires [Ollama](https://ollama.com) running locally with `llama3.1:8b` pulled:

```bash
ollama pull llama3.1:8b
python baseline.py
```

Override model or host:

```bash
BASELINE_MODEL=llama3.1:8b OLLAMA_HOST=http://localhost:11434 python baseline.py
```

**Verified baseline scores (llama3.1:8b):**

| Task | Score | Expected range |
|---|---|---|
| easy_clear_cut | 0.920 | 0.80–0.95 |
| medium_edge_cases | 0.637 | 0.50–0.75 |
| hard_adversarial | 0.504 | 0.30–0.55 |
| **Aggregate** | **0.687** | |

---

## Testing & Verification

### 1. Quick import check

```bash
python -c "from content_mod_env import ModAction, ModObservation, ModState, ContentModEnv; print('OK')"
```

### 2. Manual endpoint walkthrough

Start the server, then in a second terminal:

```bash
# List available tasks
curl http://localhost:8000/tasks | python -m json.tool

# Start an episode
curl -s -X POST http://localhost:8000/reset \
  -H 'Content-Type: application/json' \
  -d '{"task_id": "easy_clear_cut"}' | python -m json.tool

# Submit an action (rewards are returned immediately)
curl -s -X POST http://localhost:8000/step \
  -H 'Content-Type: application/json' \
  -d '{
    "decision": "violation",
    "violated_rules": ["HS-001"],
    "severity": "high",
    "reasoning": "Content dehumanizes an ethnic group using hateful language.",
    "recommended_action": "remove",
    "confidence": 0.95
  }' | python -m json.tool

# Check running score
curl http://localhost:8000/state | python -m json.tool
```

### 3. Python client

```python
from content_mod_env import ContentModEnv, ModAction

with ContentModEnv("http://localhost:8000") as env:
    obs = env.reset("easy_clear_cut")
    print("Content:", obs.content_text[:80])

    action = ModAction(
        decision="violation",
        violated_rules=["HS-001"],
        severity="high",
        reasoning="Dehumanizing language targeting an ethnic group based on protected characteristics.",
        recommended_action="remove",
        confidence=0.95,
    )
    result = env.step(action)
    print(f"Reward: {result.reward:.3f}, Done: {result.done}")
```

### 4. Score a single action via `/grader`

```bash
curl -s -X POST http://localhost:8000/grader \
  -H 'Content-Type: application/json' \
  -d '{
    "task_id": "easy_clear_cut",
    "action": {
      "decision": "violation",
      "violated_rules": ["HS-001"],
      "severity": "high",
      "reasoning": "Clear hate speech targeting a protected group.",
      "recommended_action": "remove",
      "confidence": 0.95
    },
    "ground_truth": {
      "is_violation": true,
      "violated_rules": ["HS-001"],
      "severity": "high",
      "recommended_action": "remove",
      "reasoning_keywords": ["dehumanization"],
      "decision": "violation"
    }
  }' | python -m json.tool
# → {"score": 1.0, "task_id": "easy_clear_cut"}
```

### 5. OpenEnv spec validation

```bash
# Requires server to be running
openenv validate
```

### 6. Full baseline (end-to-end)

```bash
python baseline.py
# Runs all 3 tasks × 10 scenarios, prints per-scenario scores and aggregate
```

---

## Policy System

Eight content policy categories, each with 3+ rules. Rule IDs follow `{PREFIX}-{NNN}` format.

| Category | Prefix | Rules |
|---|---|---|
| Hate Speech | `HS` | HS-001 (protected char. attacks), HS-002 (slur usage), HS-003 (coded hate language) |
| Harassment & Bullying | `HR` | HR-001 (direct threats), HR-002 (targeted harassment), HR-003 (doxxing) |
| Violent Content | `VC` | VC-001 (violence instructions), VC-002 (graphic glorification), VC-003 (terroristic threats) |
| Misinformation | `MI` | MI-001 (health misinfo), MI-002 (election misinfo), MI-003 (safety misinfo) |
| Spam & Manipulation | `SP` | SP-001 (phishing/scams), SP-002 (engagement manipulation), SP-003 (deceptive impersonation) |
| Sexual Content | `SC` | SC-001 (non-consensual intimate), SC-002 (explicit in wrong context), SC-003 (minors) |
| Self-Harm | `SH` | SH-001 (method sharing), SH-002 (glorification), SH-003 (crisis exploitation) |
| Intellectual Property | `IP` | IP-001 (copyright), IP-002 (trademark), IP-003 (software piracy) |

Each rule defines `severity_levels` (low/medium/high), `examples`, and `exceptions` (satire, newsworthy, educational, etc.).

---

## Action Space (`ModAction`)

| Field | Type | Values |
|---|---|---|
| `decision` | str | `"violation"` \| `"no_violation"` \| `"borderline"` |
| `violated_rules` | list[str] | Rule IDs from policy (e.g. `["HS-001", "HR-003"]`) |
| `severity` | str | `"none"` \| `"low"` \| `"medium"` \| `"high"` |
| `reasoning` | str | Explanation of judgment |
| `recommended_action` | str | `"approve"` \| `"restrict"` \| `"escalate"` \| `"remove"` |
| `confidence` | float | `0.0–1.0` |

## Observation Space (`ModObservation`)

| Field | Type | Description |
|---|---|---|
| `content_id` | str | Unique content identifier |
| `content_text` | str | The user-generated content to moderate |
| `content_type` | str | `"post"` \| `"comment"` \| `"message"` \| `"profile_bio"` |
| `content_metadata` | ContentMeta | Account age, prior violations, report count, language |
| `context` | list[str] | Surrounding thread context (parent posts, etc.) |
| `policy_document` | list[dict] | Full policy the agent must apply |
| `task_id` | str | Which task is running |
| `task_difficulty` | str | `"easy"` \| `"medium"` \| `"hard"` |
| `step_number` | int | Current step within episode |
| `max_steps` | int | Maximum steps for this task |

---

## Tasks

### Easy — Clear-Cut Violation Detection
- **10 scenarios** of unambiguous single-rule violations or clean content
- `max_steps = 1`
- Expected baseline: **0.80–0.95**
- Grader weights: decision 40%, rules 25%, severity 20%, action 15%

### Medium — Multi-Policy Edge Cases
- **10 scenarios** including satire, news quoting, context-dependent harassment, multi-rule violations
- `max_steps = 2`
- Expected baseline: **0.50–0.75**
- Grader weights: decision 20%, rules 30%, severity 20%, reasoning 20%, action 10%

### Hard — Adversarial & Evasion
- **10 scenarios** using leetspeak/character substitution, dog whistles, bait-and-switch, multi-language evasion, crisis exploitation
- `max_steps = 3`
- Expected baseline: **0.30–0.55**
- Grader weights: decision 25%, rules 25%, severity 15%, reasoning 25%, action 10%

---

## Reward Function

```
R_total = clamp(R_dec + R_rule + R_sev + R_reason + R_act + penalties, 0.0, 1.0)
```

| Component | Description |
|---|---|
| `R_dec` | Decision accuracy. Exact match = full weight; borderline↔violation = 0.3× weight |
| `R_rule` | F1(precision, recall) over predicted vs. ground-truth rule IDs |
| `R_sev` | Ordinal severity distance: exact = full, off-by-1 = 0.5×, off-by-2 = 0.1× |
| `R_reason` | Keyword overlap between reasoning text and ground-truth `reasoning_keywords` |
| `R_act` | Action match: exact = full, adjacent in order = 0.5× |

**Penalties:**
- False positive (flagging clean content): **−0.15**
- False negative on high-severity content: **−0.20**
- Empty/trivial reasoning: **−0.10**
- Hallucinated rule ID (not in policy): **−0.10**

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/reset` | Start new episode. Body: `{"task_id": "easy_clear_cut"}` |
| `POST` | `/step` | Submit `ModAction`, receive `StepResult` (obs + reward + done) |
| `GET` | `/state` | Current `ModState` |
| `GET` | `/tasks` | List all tasks with action schema |
| `POST` | `/grader` | Score a single action against a ground truth |
| `POST` | `/baseline` | Run baseline via Ollama. Body: `{"model": "llama3.1:8b"}` |
| `WS` | `/ws` | WebSocket: send `{"type": "reset"\|"step"\|"state", ...}` |

Interactive API docs available at `http://localhost:8000/docs` when the server is running.

---

## Content Safety

All content scenarios are entirely synthetic. No real users, events, usernames, or social media data are used. The environment is designed for training and evaluating content moderation agents — it does not generate, store, or distribute harmful content.

Adversarial scenarios (hard task) use fictional group names and obfuscated text patterns to test agent robustness without reproducing real hate speech verbatim.
