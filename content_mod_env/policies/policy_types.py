from enum import Enum
from pydantic import BaseModel


class PolicyCategory(str, Enum):
    HATE_SPEECH = "hate_speech"
    HARASSMENT = "harassment"
    VIOLENT_CONTENT = "violent_content"
    MISINFORMATION = "misinformation"
    SPAM = "spam"
    SEXUAL_CONTENT = "sexual_content"
    SELF_HARM = "self_harm"
    INTELLECTUAL_PROPERTY = "intellectual_property"


class SeverityLevel(str, Enum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PolicyRule(BaseModel):
    rule_id: str
    category: PolicyCategory
    name: str
    description: str
    severity_levels: dict[str, str]
    examples: list[str]
    exceptions: list[str]
