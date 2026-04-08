import uuid

from content_mod_env.graders.grader import TaskGrader
from content_mod_env.models import ModAction, ModObservation, ModState, StepResult
from content_mod_env.tasks.task_easy import EasyTask
from content_mod_env.tasks.task_hard import HardTask
from content_mod_env.tasks.task_medium import MediumTask

_TASKS = {
    "easy_clear_cut": EasyTask(),
    "medium_edge_cases": MediumTask(),
    "hard_adversarial": HardTask(),
}


class ContentModEnvironment:
    """
    Manages a single episode of the content moderation environment.
    Thread-safety must be handled externally (e.g., with a lock in the FastAPI app).
    """

    def __init__(self) -> None:
        self._state: ModState | None = None
        self._task = None
        self._scenarios: list = []
        self._grader = TaskGrader()

    # ── Public API ────────────────────────────────────────────────────────────

    def reset(self, task_id: str = "easy_clear_cut") -> ModObservation:
        if task_id not in _TASKS:
            raise ValueError(f"Unknown task_id '{task_id}'. Valid: {list(_TASKS)}")

        self._task = _TASKS[task_id]
        self._scenarios = self._task.get_scenarios()
        self._state = ModState(
            episode_id=str(uuid.uuid4()),
            task_id=task_id,
        )
        return self._task.scenario_to_observation(self._scenarios[0], step_number=0)

    def step(self, action: ModAction) -> StepResult:
        if self._state is None or self._state.done:
            raise RuntimeError("Call reset() before step(), or episode is already done.")

        step = self._state.step_count
        scenario = self._scenarios[step]
        reward = self._grader.grade(self._state.task_id, action, scenario.ground_truth)

        # Update state
        self._state.step_count += 1
        self._state.actions_taken.append(action)
        self._state.contents_reviewed += 1
        # Running average score
        n = self._state.step_count
        self._state.score = (self._state.score * (n - 1) + reward) / n

        if action.decision == scenario.ground_truth.decision:
            self._state.correct_decisions += 1

        done = self._state.step_count >= min(self._task.max_steps, len(self._scenarios))
        self._state.done = done

        if done:
            next_obs = self._task.scenario_to_observation(scenario, step_number=step)
        else:
            next_scenario = self._scenarios[self._state.step_count]
            next_obs = self._task.scenario_to_observation(
                next_scenario, step_number=self._state.step_count
            )

        return StepResult(
            observation=next_obs,
            reward=reward,
            done=done,
            info={"scenario_id": scenario.content_id, "step": step},
        )

    @property
    def state(self) -> ModState:
        if self._state is None:
            raise RuntimeError("No active episode — call reset() first.")
        return self._state

    @property
    def valid_task_ids(self) -> list[str]:
        return list(_TASKS.keys())
