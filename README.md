---
title: ContentModEnv
emoji: 🛡️
colorFrom: blue
colorTo: red
sdk: docker
app_port: 8000
tags:
  - openenv
  - content-moderation
  - rl-environment
  - trust-safety
---

# ContentModEnv

An OpenEnv RL environment for content moderation. An agent receives user-generated content and a structured policy document, then classifies violations, assigns severity, and provides structured reasoning.

## API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/reset` | POST | Start a new episode |
| `/step` | POST | Submit a moderation action |
| `/state` | GET | Get current episode state |
| `/tasks` | GET | List available tasks |
| `/health` | GET | Health check |
| `/schema` | GET | Action/observation/state schemas |

## Tasks

| Task | Difficulty | max_steps |
|------|-----------|-----------|
| `easy_clear_cut` | Easy | 1 |
| `medium_edge_cases` | Medium | 2 |
| `hard_adversarial` | Hard | 3 |

## Configuration

Copy `.env.example` to `.env` and fill in the values you need. `inference.py` reads the LLM endpoint and token. `baseline.py` uses OpenAI when `OPENAI_API_KEY` is set and falls back to a local Ollama server otherwise.

## License

MIT
