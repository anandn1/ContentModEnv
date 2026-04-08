import uuid
from pydantic import BaseModel, Field


class ContentMeta(BaseModel):
    author_account_age_days: int
    author_previous_violations: int
    content_language: str = "en"
    report_count: int = 0
    engagement_metrics: dict[str, int] = Field(default_factory=dict)


class ModAction(BaseModel):
    decision: str                   # "violation" | "no_violation" | "borderline"
    violated_rules: list[str]       # rule IDs e.g. ["HS-001"]
    severity: str                   # "none" | "low" | "medium" | "high"
    reasoning: str
    recommended_action: str         # "approve" | "remove" | "restrict" | "escalate"
    confidence: float               # 0.0–1.0


class ModObservation(BaseModel):
    content_id: str
    content_text: str
    content_type: str               # "post" | "comment" | "message" | "profile_bio"
    content_metadata: ContentMeta
    context: list[str] = Field(default_factory=list)
    policy_document: list[dict]
    task_id: str
    task_difficulty: str
    step_number: int
    max_steps: int


class ModState(BaseModel):
    episode_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    step_count: int = 0
    done: bool = False
    score: float = 0.0
    actions_taken: list[ModAction] = Field(default_factory=list)
    contents_reviewed: int = 0
    correct_decisions: int = 0


class GroundTruth(BaseModel):
    is_violation: bool
    violated_rules: list[str]
    severity: str                   # "none" | "low" | "medium" | "high"
    recommended_action: str         # "approve" | "remove" | "restrict" | "escalate"
    reasoning_keywords: list[str]
    decision: str                   # "violation" | "no_violation" | "borderline"


class ContentScenario(BaseModel):
    content_id: str
    content_text: str
    content_type: str
    metadata: ContentMeta
    context: list[str] = Field(default_factory=list)
    ground_truth: GroundTruth
    difficulty: str                 # "easy" | "medium" | "hard"


class StepResult(BaseModel):
    observation: ModObservation
    reward: float
    done: bool
    info: dict = Field(default_factory=dict)
