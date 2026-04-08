import json
import os
import subprocess
import sys
from threading import Lock

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from content_mod_env.graders.grader import TaskGrader
from content_mod_env.models import GroundTruth, ModAction, ModObservation, ModState, StepResult
from content_mod_env.server.environment import ContentModEnvironment

app = FastAPI(
    title="ContentModEnv",
    description="OpenEnv RL environment for content moderation",
    version="0.1.0",
)

# Module-level singleton + lock for thread safety
_env = ContentModEnvironment()
_env_lock = Lock()
_grader = TaskGrader()


# ─── Request / Response schemas ────────────────────────────────────────────────

class ResetRequest(BaseModel):
    task_id: str = "easy_clear_cut"


class GraderRequest(BaseModel):
    task_id: str
    action: ModAction
    ground_truth: GroundTruth


class BaselineRequest(BaseModel):
    model: str | None = None  # None = use backend default (gpt-4o-mini or llama3.1:8b)
    ollama_host: str = "http://localhost:11434"


# ─── Standard OpenEnv endpoints ────────────────────────────────────────────────

@app.post("/reset", response_model=ModObservation)
def reset(req: ResetRequest = ResetRequest()):
    with _env_lock:
        try:
            obs = _env.reset(req.task_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    return obs


@app.post("/step", response_model=StepResult)
def step(action: ModAction):
    with _env_lock:
        try:
            result = _env.step(action)
        except RuntimeError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    return result


@app.get("/state", response_model=ModState)
def get_state():
    with _env_lock:
        try:
            return _env.state
        except RuntimeError as exc:
            raise HTTPException(status_code=400, detail=str(exc))


# ─── Required additional endpoints ────────────────────────────────────────────

@app.get("/tasks")
def list_tasks():
    return [
        {
            "id": "easy_clear_cut",
            "description": "Clear-cut single-rule violation detection",
            "difficulty": "easy",
            "max_steps": 1,
            "action_schema": _action_schema(),
        },
        {
            "id": "medium_edge_cases",
            "description": "Multi-policy edge cases with contextual ambiguity",
            "difficulty": "medium",
            "max_steps": 2,
            "action_schema": _action_schema(),
        },
        {
            "id": "hard_adversarial",
            "description": "Adversarial and borderline content with evasion techniques",
            "difficulty": "hard",
            "max_steps": 3,
            "action_schema": _action_schema(),
        },
    ]


@app.post("/grader")
def grade_action(req: GraderRequest):
    score = _grader.grade(req.task_id, req.action, req.ground_truth)
    return {"score": score, "task_id": req.task_id}


@app.post("/baseline")
def run_baseline(req: BaselineRequest = BaselineRequest()):
    baseline_script = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "baseline.py"
    )
    env = {**os.environ, "OLLAMA_HOST": req.ollama_host}
    if req.model:
        env["BASELINE_MODEL"] = req.model
    try:
        proc = subprocess.run(
            [sys.executable, baseline_script],
            capture_output=True,
            text=True,
            timeout=300,
            env=env,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Baseline script timed out")

    if proc.returncode != 0:
        raise HTTPException(
            status_code=500,
            detail=f"Baseline script failed: {proc.stderr[-1000:]}",
        )

    # Extract the final JSON block from stdout
    lines = proc.stdout.strip().splitlines()
    json_lines: list[str] = []
    in_json = False
    for line in lines:
        if line.strip().startswith("{"):
            in_json = True
        if in_json:
            json_lines.append(line)

    try:
        results = json.loads("\n".join(json_lines))
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail=f"Could not parse baseline output: {proc.stdout[-500:]}")

    return results


# ─── WebSocket ────────────────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"error": "Invalid JSON"})
                continue

            msg_type = msg.get("type")

            # Support both legacy {type, task_id/action} and openenv-core {type, data} formats
            data = msg.get("data", {})

            if msg_type == "reset":
                task_id = data.get("task_id") or msg.get("task_id", "easy_clear_cut")
                with _env_lock:
                    try:
                        obs = _env.reset(task_id)
                        await websocket.send_json({
                            "type": "observation",
                            "data": {
                                "observation": obs.model_dump(),
                                "reward": None,
                                "done": False,
                            },
                        })
                    except ValueError as exc:
                        await websocket.send_json({"type": "error", "data": {"message": str(exc)}})

            elif msg_type == "step":
                action_data = data or msg.get("action")
                if not action_data:
                    await websocket.send_json({"type": "error", "data": {"message": "Missing action data"}})
                    continue
                with _env_lock:
                    try:
                        action = ModAction(**action_data)
                        result = _env.step(action)
                        await websocket.send_json({
                            "type": "observation",
                            "data": {
                                "observation": result.observation.model_dump(),
                                "reward": result.reward,
                                "done": result.done,
                            },
                        })
                    except (RuntimeError, Exception) as exc:
                        await websocket.send_json({"type": "error", "data": {"message": str(exc)}})

            elif msg_type == "state":
                with _env_lock:
                    try:
                        await websocket.send_json({
                            "type": "state",
                            "data": _env.state.model_dump(),
                        })
                    except RuntimeError as exc:
                        await websocket.send_json({"type": "error", "data": {"message": str(exc)}})

            else:
                await websocket.send_json({"error": f"Unknown message type: {msg_type}"})

    except WebSocketDisconnect:
        pass


# ─── OpenEnv standard endpoints ───────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/metadata")
def metadata():
    return {
        "name": "ContentModEnv",
        "description": "OpenEnv RL environment for content moderation — classify policy violations, assign severity, and provide structured reasoning.",
        "version": "0.1.0",
        "tasks": ["easy_clear_cut", "medium_edge_cases", "hard_adversarial"],
    }


@app.get("/schema")
def schema():
    return {
        "action": ModAction.model_json_schema(),
        "observation": ModObservation.model_json_schema(),
        "state": ModState.model_json_schema(),
    }


@app.post("/mcp")
async def mcp(request: dict = None):
    """Minimal JSON-RPC 2.0 endpoint for MCP protocol compatibility."""
    if request is None:
        request = {}
    method = request.get("method", "")
    req_id = request.get("id", None)
    if method == "tools/list":
        result = {"tools": []}
    else:
        result = {"message": "ContentModEnv MCP endpoint"}
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


# ─── Entry point ──────────────────────────────────────────────────────────────

def main() -> None:
    uvicorn.run("content_mod_env.server.app:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _action_schema() -> dict:
    return {
        "decision": {"type": "string", "enum": ["violation", "no_violation", "borderline"]},
        "violated_rules": {"type": "array", "items": {"type": "string"}},
        "severity": {"type": "string", "enum": ["none", "low", "medium", "high"]},
        "reasoning": {"type": "string"},
        "recommended_action": {"type": "string", "enum": ["approve", "remove", "restrict", "escalate"]},
        "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
    }
