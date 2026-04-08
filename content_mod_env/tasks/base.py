from abc import ABC, abstractmethod

from content_mod_env.models import ContentScenario, ModObservation
from content_mod_env.policies.policy_registry import POLICY_REGISTRY


class BaseTask(ABC):
    task_id: str
    difficulty: str
    max_steps: int

    @abstractmethod
    def get_scenarios(self) -> list[ContentScenario]: ...

    def get_policy_document(self) -> list[dict]:
        return [rule.model_dump() for rule in POLICY_REGISTRY]

    def scenario_to_observation(self, scenario: ContentScenario, step_number: int) -> ModObservation:
        return ModObservation(
            content_id=scenario.content_id,
            content_text=scenario.content_text,
            content_type=scenario.content_type,
            content_metadata=scenario.metadata,
            context=scenario.context,
            policy_document=self.get_policy_document(),
            task_id=self.task_id,
            task_difficulty=self.difficulty,
            step_number=step_number,
            max_steps=self.max_steps,
        )
