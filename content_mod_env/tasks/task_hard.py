from content_mod_env.content.generator import get_scenarios_for_task
from content_mod_env.models import ContentScenario
from content_mod_env.tasks.base import BaseTask


class HardTask(BaseTask):
    task_id = "hard_adversarial"
    difficulty = "hard"
    max_steps = 3

    def get_scenarios(self) -> list[ContentScenario]:
        return get_scenarios_for_task(self.task_id, self.difficulty, count=10)
