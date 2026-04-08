from content_mod_env.content.generator import get_scenarios_for_task
from content_mod_env.models import ContentScenario
from content_mod_env.tasks.base import BaseTask


class MediumTask(BaseTask):
    task_id = "medium_edge_cases"
    difficulty = "medium"
    max_steps = 2

    def get_scenarios(self) -> list[ContentScenario]:
        return get_scenarios_for_task(self.task_id, self.difficulty, count=10)
