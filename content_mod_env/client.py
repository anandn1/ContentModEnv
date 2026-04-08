import httpx

from content_mod_env.models import ModAction, ModObservation, ModState, StepResult


class ContentModEnv:
    """
    Synchronous HTTP client for ContentModEnv.

    Usage:
        with ContentModEnv("http://localhost:8000") as env:
            obs = env.reset("easy_clear_cut")
            result = env.step(action)
    """

    def __init__(self, base_url: str = "http://localhost:8000", timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout)

    def reset(self, task_id: str = "easy_clear_cut") -> ModObservation:
        resp = self._client.post("/reset", json={"task_id": task_id})
        resp.raise_for_status()
        return ModObservation(**resp.json())

    def step(self, action: ModAction) -> StepResult:
        resp = self._client.post("/step", json=action.model_dump())
        resp.raise_for_status()
        return StepResult(**resp.json())

    def get_state(self) -> ModState:
        resp = self._client.get("/state")
        resp.raise_for_status()
        return ModState(**resp.json())

    def get_tasks(self) -> list[dict]:
        resp = self._client.get("/tasks")
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "ContentModEnv":
        return self

    def __exit__(self, *args) -> None:
        self.close()
