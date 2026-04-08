import random

from content_mod_env.content.content_bank import CONTENT_BANK
from content_mod_env.models import ContentScenario


def get_scenarios_for_task(task_id: str, difficulty: str, count: int = 10) -> list[ContentScenario]:
    """
    Deterministically select `count` scenarios for a given task difficulty.
    Same task_id always returns the same ordered list.
    """
    rng = random.Random(hash(task_id) & 0xFFFFFFFF)
    candidates = [s for s in CONTENT_BANK if s.difficulty == difficulty]
    # Tile if fewer candidates than requested
    if len(candidates) < count:
        candidates = (candidates * (count // len(candidates) + 1))[:count]
    shuffled = candidates[:]
    rng.shuffle(shuffled)
    return shuffled[:count]
