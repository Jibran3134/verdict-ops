from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Dimension(str, Enum):
    demand_pain = "demand_pain"
    competition = "competition"
    differentiation = "differentiation"
    feasibility = "feasibility"
    risk = "risk"
    learning = "learning"


DIMENSIONS = list(Dimension)


class Profile(StrictModel):
    skills: list[str] = Field(default_factory=lambda: ["python"], max_length=30)
    hours_per_week: float = Field(default=10, gt=0, le=100)
    weeks_available: int = Field(default=6, ge=1, le=104)
    team_size: int = Field(default=2, ge=1, le=20)
    compute: Literal["laptop", "free_gpu", "paid"] = "laptop"
    goal: Literal["startup", "portfolio", "course_project"] = "course_project"
    interests: list[str] = Field(default_factory=lambda: ["developer tools"], max_length=20)

    @property
    def available_hours(self) -> float:
        # Hours are the entire team's weekly allocation, not per member.
        return self.hours_per_week * self.weeks_available


class IdeaInput(StrictModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=20, max_length=12000)
    niche: str = Field(default="", max_length=100)
    estimated_hours: float | None = Field(default=None, gt=0, le=100000)
    required_skills: list[str] = Field(default_factory=list, max_length=30)
    budget_usd: float = Field(default=0.05, ge=0, le=10)
    max_steps: int = Field(default=40, ge=5, le=100)
    max_tokens: int = Field(default=16000, ge=100, le=100000)
    max_pages: int = Field(default=20, ge=0, le=100)
    deep_search: bool = False
    parent_idea_id: str | None = None


class Evidence(StrictModel):
    evidence_id: str
    card_id: str
    name: str
    quote: str
    source: str
    url: HttpUrl
    independent_key: str
    published_at: str | None = None
    fetched_at: str
    niche_tags: list[str] = Field(default_factory=list)
    relevance: float = 0
    kind: str = "product"


class DimensionScore(StrictModel):
    dimension: Dimension
    score: float | None = Field(default=None, ge=0, le=5)
    confidence: float = Field(default=0, ge=0, le=1)
    evidence_ids: list[str] = Field(default_factory=list)
    features: dict[str, float] = Field(default_factory=dict)
    reason: str
    rubric_version: str = "v1"
    model: str = "computed-features-v1"

    @model_validator(mode="after")
    def require_evidence(self):
        if self.score is not None and not self.evidence_ids:
            raise ValueError("A non-abstaining score must cite evidence")
        return self


class Objection(StrictModel):
    dimension: Dimension
    claim: str
    evidence_ids: list[str]
    accepted: bool = False


class GateInputs(StrictModel):
    independent_sources: int = Field(ge=0)
    platforms: int = Field(ge=0)
    estimated_hours: float | None = Field(default=None, gt=0)
    available_hours: float = Field(gt=0)
    risk_blocker: str | None = None
    duplicate_product: str | None = None
    risk_assessed: bool = False
    duplicate_assessed: bool = False


class VerdictInput(StrictModel):
    scores: list[DimensionScore]
    gates: GateInputs
    goal: Literal["startup", "portfolio", "course_project"] = "course_project"
    objections: list[Objection] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_dimensions(self):
        if len({s.dimension for s in self.scores}) != len(self.scores):
            raise ValueError("Duplicate dimension scores")
        return self


class VerdictOutput(BaseModel):
    model_config = ConfigDict(extra="allow")
    verdict: Literal["GO", "PIVOT", "NO-GO", "INSUFFICIENT_EVIDENCE"]
    stability: Literal["STABLE", "BORDERLINE"]
    score: float | None = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)
    gates: dict[str, dict]
    scores: list[DimensionScore]
    weights: dict[str, float]
    thresholds: dict[str, float]
    reason: str
    versions: dict[str, str | int]
    sensitivity: dict
    what_would_make_go: list[dict]


class CardInput(StrictModel):
    name: str = Field(min_length=1, max_length=300)
    text: str = Field(min_length=10, max_length=50000)
    source: str = Field(min_length=2, max_length=40)
    url: HttpUrl
    independent_key: str = Field(min_length=3, max_length=500)
    niche_tags: list[str] = Field(default_factory=list)
    published_at: str | None = None
    kind: str = "product"
