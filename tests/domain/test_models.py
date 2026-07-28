from datetime import UTC, date, datetime
from importlib import import_module

import pytest
from pydantic import ValidationError


def models():
    try:
        return import_module("wealthpilot.domain.models")
    except ModuleNotFoundError:
        pytest.fail("wealthpilot.domain.models is not implemented")


def test_ips_requires_allocations_to_sum_to_one() -> None:
    domain = models()

    with pytest.raises(ValidationError, match="target_allocations"):
        domain.InvestmentPolicyStatement(
            risk_score=3,
            investment_horizon_years=10,
            emergency_fund_months=9,
            target_allocations={"equity": 0.6, "cash": 0.1},
            rebalance_band=0.05,
        )


def test_portfolio_rejects_duplicate_market_ticker() -> None:
    domain = models()
    holding = {
        "ticker": "600519",
        "name": "贵州茅台",
        "market": "CN",
        "asset_type": "equity",
        "quantity": 10,
        "market_value": 15000,
        "currency": "CNY",
    }

    with pytest.raises(ValidationError, match="duplicate holding"):
        domain.PortfolioSnapshot(
            as_of=datetime(2026, 7, 28, 16, tzinfo=UTC),
            base_currency="CNY",
            holdings=[holding, holding],
            cash=5000,
        )


def test_portfolio_total_value_includes_cash() -> None:
    domain = models()
    snapshot = domain.PortfolioSnapshot(
        as_of=datetime(2026, 7, 28, 16, tzinfo=UTC),
        base_currency="CNY",
        holdings=[
            {
                "ticker": "510300",
                "name": "沪深300ETF",
                "market": "ETF",
                "asset_type": "etf",
                "quantity": 1000,
                "market_value": 4200,
                "currency": "CNY",
            }
        ],
        cash=800,
    )

    assert snapshot.total_value == 5000


def test_evidence_requires_aware_timestamps_and_valid_availability_order() -> None:
    domain = models()

    with pytest.raises(ValidationError, match="timezone-aware"):
        domain.EvidenceItem(
            market="CN",
            ticker_or_scope="600519",
            source_tier="S1",
            source_name="巨潮资讯",
            source_kind="filing",
            title="年度报告",
            url="https://www.cninfo.com.cn/example",
            fiscal_period_end=date(2025, 12, 31),
            published_at=datetime(2026, 3, 28, 18),
            available_as_of=datetime(2026, 3, 28, 18, tzinfo=UTC),
            retrieved_at=datetime(2026, 7, 28, 18, tzinfo=UTC),
            content_hash="a" * 64,
            claim_type="verified_fact",
            license_scope="personal",
        )

    with pytest.raises(ValidationError, match="available_as_of"):
        domain.EvidenceItem(
            market="US",
            ticker_or_scope="AAPL",
            source_tier="S1",
            source_name="SEC EDGAR",
            source_kind="filing",
            title="10-K",
            url="https://www.sec.gov/example",
            published_at=datetime(2026, 3, 28, 18, tzinfo=UTC),
            available_as_of=datetime(2026, 3, 27, 18, tzinfo=UTC),
            retrieved_at=datetime(2026, 7, 28, 18, tzinfo=UTC),
            content_hash="b" * 64,
            claim_type="verified_fact",
            license_scope="personal",
        )


def test_recommendation_rejects_direct_trade_language() -> None:
    domain = models()

    with pytest.raises(ValidationError, match="direct trade instruction"):
        domain.PortfolioRecommendation(
            scope="security",
            target="AAPL",
            grade="research",
            confidence=0.7,
            thesis="基本面保持稳定，但请立即买入。",
            supporting_evidence_ids=["ev-1"],
            contradicting_evidence_ids=[],
            portfolio_impact="关注单一科技股暴露。",
            risk_flags=[],
            next_actions=["立即买入 100 股"],
            review_triggers=["下一次财报"],
            analysis_as_of=datetime(2026, 7, 28, 18, tzinfo=UTC),
        )

