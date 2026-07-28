from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Literal
from uuid import uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    computed_field,
    field_validator,
    model_validator,
)


def _id() -> str:
    return str(uuid4())


def _require_aware(value: datetime, field_name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")


class Market(StrEnum):
    CN = "CN"
    US = "US"
    ETF = "ETF"
    GLOBAL = "GLOBAL"


class SourceTier(StrEnum):
    S1 = "S1"
    S2 = "S2"
    S3 = "S3"
    S4 = "S4"
    S5 = "S5"


class ClaimType(StrEnum):
    VERIFIED_FACT = "verified_fact"
    MANAGEMENT_CLAIM = "management_claim"
    DERIVED_METRIC = "derived_metric"
    MEDIA_REPORT = "media_report"
    SENTIMENT_SIGNAL = "sentiment_signal"


class LicenseScope(StrEnum):
    PERSONAL = "personal"
    DEMO = "demo"
    REDISTRIBUTABLE = "redistributable"


class RecommendationGrade(StrEnum):
    MAINTAIN = "maintain"
    WATCH = "watch"
    RESEARCH = "research"
    REBALANCE_CANDIDATE = "rebalance_candidate"


class FindingStatus(StrEnum):
    COMPLETE = "complete"
    DEGRADED = "degraded"
    NO_DATA = "no_data"
    FAILED = "failed"


class RunKind(StrEnum):
    DAILY = "daily_intelligence"
    WEEKLY = "weekly_review"
    SECURITY = "security_research"


class RunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    DEGRADED = "degraded"
    FAILED = "failed"


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class InvestmentPolicyStatement(FrozenModel):
    ips_id: str = Field(default_factory=_id)
    base_currency: str = Field(default="CNY", min_length=3, max_length=3)
    risk_score: int = Field(ge=1, le=5)
    investment_horizon_years: int = Field(ge=1, le=80)
    emergency_fund_months: int = Field(ge=0, le=60)
    target_allocations: dict[str, float]
    rebalance_band: float = Field(gt=0, le=0.5)
    forbidden_assets: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now().astimezone())

    @field_validator("target_allocations")
    @classmethod
    def allocations_sum_to_one(cls, value: dict[str, float]) -> dict[str, float]:
        if not value or any(weight < 0 or weight > 1 for weight in value.values()):
            raise ValueError("target_allocations must contain weights between 0 and 1")
        if abs(sum(value.values()) - 1.0) > 1e-6:
            raise ValueError("target_allocations must sum to 1")
        return value

    @model_validator(mode="after")
    def validate_created_at(self) -> InvestmentPolicyStatement:
        _require_aware(self.created_at, "created_at")
        return self


class Holding(FrozenModel):
    ticker: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    market: Market
    asset_type: Literal["equity", "etf"]
    quantity: float = Field(ge=0)
    market_value: float = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    cost_basis: float | None = Field(default=None, ge=0)


class PortfolioSnapshot(FrozenModel):
    snapshot_id: str = Field(default_factory=_id)
    as_of: datetime
    base_currency: str = Field(default="CNY", min_length=3, max_length=3)
    holdings: list[Holding]
    cash: float = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_snapshot(self) -> PortfolioSnapshot:
        _require_aware(self.as_of, "as_of")
        identities = [(holding.market, holding.ticker.upper()) for holding in self.holdings]
        if len(identities) != len(set(identities)):
            raise ValueError("duplicate holding for the same market and ticker")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total_value(self) -> float:
        return self.cash + sum(holding.market_value for holding in self.holdings)


class EvidenceItem(FrozenModel):
    evidence_id: str = Field(default_factory=_id)
    market: Market
    ticker_or_scope: str = Field(min_length=1, max_length=64)
    source_tier: SourceTier
    source_name: str = Field(min_length=1, max_length=120)
    source_kind: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=300)
    url: HttpUrl
    speaker: str | None = Field(default=None, max_length=120)
    fiscal_period_end: date | None = None
    published_at: datetime
    available_as_of: datetime
    retrieved_at: datetime
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    claim_type: ClaimType
    parsed_metrics: dict[str, float | int | str] = Field(default_factory=dict)
    license_scope: LicenseScope
    content_excerpt: str | None = Field(default=None, max_length=2000)
    conflict_key: str | None = Field(default=None, max_length=180)

    @model_validator(mode="after")
    def validate_evidence(self) -> EvidenceItem:
        for field_name in ("published_at", "available_as_of", "retrieved_at"):
            _require_aware(getattr(self, field_name), field_name)
        if self.available_as_of < self.published_at:
            raise ValueError("available_as_of cannot be earlier than published_at")
        if self.claim_type is ClaimType.VERIFIED_FACT and self.source_tier is not SourceTier.S1:
            raise ValueError("verified_fact requires an S1 source")
        if self.claim_type is ClaimType.MANAGEMENT_CLAIM and self.source_tier is SourceTier.S1:
            raise ValueError("management_claim cannot be promoted to S1")
        return self


class AgentFinding(FrozenModel):
    finding_id: str = Field(default_factory=_id)
    agent_id: str
    status: FindingStatus
    summary: str
    confidence: float = Field(ge=0, le=1)
    evidence_ids: list[str] = Field(default_factory=list)
    opposing_evidence_ids: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    data_gaps: list[str] = Field(default_factory=list)
    analysis_as_of: datetime

    @model_validator(mode="after")
    def validate_analysis_time(self) -> AgentFinding:
        _require_aware(self.analysis_as_of, "analysis_as_of")
        return self


class ResearchVerdict(FrozenModel):
    verdict_id: str = Field(default_factory=_id)
    ticker: str
    grade: RecommendationGrade
    confidence: float = Field(ge=0, le=1)
    thesis: str
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    data_gaps: list[str] = Field(default_factory=list)
    analysis_as_of: datetime

    @model_validator(mode="after")
    def validate_analysis_time(self) -> ResearchVerdict:
        _require_aware(self.analysis_as_of, "analysis_as_of")
        return self


_DIRECT_TRADE_PHRASES = (
    "立即买入",
    "立即卖出",
    "全仓",
    "清仓",
    "buy now",
    "sell now",
    "all in",
)


class PortfolioRecommendation(FrozenModel):
    recommendation_id: str = Field(default_factory=_id)
    scope: Literal["security", "portfolio"]
    target: str
    grade: RecommendationGrade
    confidence: float = Field(ge=0, le=1)
    thesis: str
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    portfolio_impact: str
    risk_flags: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
    review_triggers: list[str] = Field(default_factory=list)
    analysis_as_of: datetime

    @model_validator(mode="after")
    def validate_recommendation(self) -> PortfolioRecommendation:
        _require_aware(self.analysis_as_of, "analysis_as_of")
        combined = " ".join([self.thesis, self.portfolio_impact, *self.next_actions]).casefold()
        if any(phrase in combined for phrase in _DIRECT_TRADE_PHRASES):
            raise ValueError("direct trade instruction is not allowed")
        return self


class DecisionLog(FrozenModel):
    decision_id: str = Field(default_factory=_id)
    recommendation_id: str
    recorded_at: datetime
    user_action: Literal["accepted", "modified", "rejected", "deferred"]
    rationale: str
    actual_action: str | None = None

    @model_validator(mode="after")
    def validate_recorded_at(self) -> DecisionLog:
        _require_aware(self.recorded_at, "recorded_at")
        return self


class ReviewOutcome(FrozenModel):
    review_id: str = Field(default_factory=_id)
    decision_id: str
    status: Literal["pending_outcome", "ready", "completed"]
    summary: str
    observed_at: datetime
    lessons: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_observed_at(self) -> ReviewOutcome:
        _require_aware(self.observed_at, "observed_at")
        return self


class NoData(FrozenModel):
    status: Literal["no_data"] = "no_data"
    provider: str
    reason: Literal[
        "authentication_required",
        "rate_limited",
        "not_found",
        "stale_data",
        "unsupported",
        "provider_error",
    ]
    message: str
    as_of: datetime
    retryable: bool

    @model_validator(mode="after")
    def validate_as_of(self) -> NoData:
        _require_aware(self.as_of, "as_of")
        return self


class RunRecord(FrozenModel):
    run_id: str = Field(default_factory=_id)
    kind: RunKind
    status: RunStatus = RunStatus.PENDING
    target: str | None = None
    analysis_as_of: datetime
    activated_agent_ids: list[str] = Field(default_factory=list)
    finding_ids: list[str] = Field(default_factory=list)
    recommendation_id: str | None = None
    error_messages: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_analysis_as_of(self) -> RunRecord:
        _require_aware(self.analysis_as_of, "analysis_as_of")
        return self
