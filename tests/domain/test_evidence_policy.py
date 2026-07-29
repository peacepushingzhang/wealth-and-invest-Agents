from datetime import UTC, datetime, timedelta
from importlib import import_module

import pytest


def domain_modules():
    try:
        models = import_module("wealthpilot.domain.models")
        policy = import_module("wealthpilot.domain.evidence")
    except ModuleNotFoundError:
        pytest.fail("evidence domain modules are not implemented")
    return models, policy


def evidence(models, *, evidence_id: str, tier: str, available_offset: int, claim_type: str):
    published_at = datetime(2026, 7, 28, 8, tzinfo=UTC)
    return models.EvidenceItem(
        evidence_id=evidence_id,
        market="CN",
        ticker_or_scope="600519",
        source_tier=tier,
        source_name="巨潮资讯" if tier == "S1" else "上证e互动",
        source_kind="filing" if tier == "S1" else "management_qa",
        title="收入增速",
        url=f"https://example.com/{evidence_id}",
        published_at=published_at,
        available_as_of=published_at + timedelta(hours=available_offset),
        retrieved_at=datetime(2026, 7, 29, 8, tzinfo=UTC),
        content_hash=evidence_id[-1] * 64,
        claim_type=claim_type,
        license_scope="personal",
        conflict_key="600519:revenue_growth:2026Q2",
    )


def test_historical_filter_excludes_evidence_not_yet_available() -> None:
    models, policy = domain_modules()
    cutoff = datetime(2026, 7, 28, 12, tzinfo=UTC)
    available = evidence(
        models, evidence_id="ev-a", tier="S1", available_offset=1, claim_type="verified_fact"
    )
    future = evidence(
        models, evidence_id="ev-b", tier="S2", available_offset=8, claim_type="management_claim"
    )

    result = policy.filter_eligible_evidence([available, future], cutoff)

    assert [item.evidence_id for item in result] == ["ev-a"]


def test_formal_disclosure_wins_conflict_with_management_claim() -> None:
    models, policy = domain_modules()
    formal = evidence(
        models, evidence_id="ev-c", tier="S1", available_offset=1, claim_type="verified_fact"
    )
    management = evidence(
        models, evidence_id="ev-d", tier="S2", available_offset=1, claim_type="management_claim"
    )

    resolutions = policy.resolve_conflicts([management, formal])

    assert len(resolutions) == 1
    assert resolutions[0].chosen.evidence_id == "ev-c"
    assert resolutions[0].suppressed_evidence_ids == ["ev-d"]
    assert resolutions[0].reason == "higher_authority_source"


def test_rebalance_candidate_requires_s1_evidence() -> None:
    models, policy = domain_modules()
    management = evidence(
        models, evidence_id="ev-e", tier="S2", available_offset=1, claim_type="management_claim"
    )
    recommendation = models.PortfolioRecommendation(
        scope="security",
        target="600519",
        grade="rebalance_candidate",
        confidence=0.8,
        thesis="估值与组合集中度需要进一步评估。",
        supporting_evidence_ids=["ev-e"],
        contradicting_evidence_ids=[],
        portfolio_impact="消费行业暴露可能超过 IPS 上限。",
        risk_flags=["concentration"],
        next_actions=["核对正式财报并检查再平衡带宽"],
        review_triggers=["正式财报发布"],
        analysis_as_of=datetime(2026, 7, 28, 12, tzinfo=UTC),
    )

    with pytest.raises(ValueError, match="S1 evidence"):
        policy.validate_recommendation_evidence(recommendation, {"ev-e": management})


def test_no_data_is_explicit_and_retryable() -> None:
    models, _ = domain_modules()

    sentinel = models.NoData(
        provider="tushare",
        reason="authentication_required",
        message="TUSHARE_TOKEN is not configured",
        as_of=datetime(2026, 7, 28, 12, tzinfo=UTC),
        retryable=True,
    )

    assert sentinel.status == "no_data"
    assert sentinel.retryable is True
