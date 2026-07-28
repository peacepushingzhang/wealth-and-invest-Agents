from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from wealthpilot.domain.models import (
    EvidenceItem,
    PortfolioRecommendation,
    RecommendationGrade,
    SourceTier,
)

_TIER_RANK = {
    SourceTier.S1: 1,
    SourceTier.S2: 2,
    SourceTier.S3: 3,
    SourceTier.S4: 4,
    SourceTier.S5: 5,
}


@dataclass(frozen=True)
class ConflictResolution:
    conflict_key: str
    chosen: EvidenceItem
    suppressed_evidence_ids: list[str]
    reason: str


def _require_aware(value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("analysis_as_of must be timezone-aware")


def filter_eligible_evidence(
    evidence: list[EvidenceItem], analysis_as_of: datetime
) -> list[EvidenceItem]:
    _require_aware(analysis_as_of)
    return sorted(
        (item for item in evidence if item.available_as_of <= analysis_as_of),
        key=lambda item: (item.available_as_of, _TIER_RANK[item.source_tier], item.evidence_id),
    )


def resolve_conflicts(evidence: list[EvidenceItem]) -> list[ConflictResolution]:
    groups: dict[str, list[EvidenceItem]] = defaultdict(list)
    for item in evidence:
        if item.conflict_key:
            groups[item.conflict_key].append(item)

    resolutions: list[ConflictResolution] = []
    for conflict_key, items in sorted(groups.items()):
        if len(items) < 2:
            continue
        ordered = sorted(
            items,
            key=lambda item: (
                _TIER_RANK[item.source_tier],
                -item.available_as_of.timestamp(),
                item.evidence_id,
            ),
        )
        chosen = ordered[0]
        reason = (
            "higher_authority_source"
            if len({item.source_tier for item in items}) > 1
            else "newer_available_source"
        )
        resolutions.append(
            ConflictResolution(
                conflict_key=conflict_key,
                chosen=chosen,
                suppressed_evidence_ids=[item.evidence_id for item in ordered[1:]],
                reason=reason,
            )
        )
    return resolutions


def validate_recommendation_evidence(
    recommendation: PortfolioRecommendation,
    evidence_by_id: dict[str, EvidenceItem],
) -> None:
    missing_ids = [
        evidence_id
        for evidence_id in recommendation.supporting_evidence_ids
        if evidence_id not in evidence_by_id
    ]
    if missing_ids:
        raise ValueError(f"missing supporting evidence: {', '.join(missing_ids)}")
    if recommendation.grade is RecommendationGrade.REBALANCE_CANDIDATE:
        sources = [
            evidence_by_id[evidence_id]
            for evidence_id in recommendation.supporting_evidence_ids
        ]
        if not any(item.source_tier is SourceTier.S1 for item in sources):
            raise ValueError("rebalance_candidate requires at least one S1 evidence item")

