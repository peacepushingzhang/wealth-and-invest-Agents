from datetime import UTC, datetime
from importlib import import_module

import pytest


def workflow_modules():
    try:
        return (
            import_module("wealthpilot.domain.models"),
            import_module("wealthpilot.graphs.workflows"),
        )
    except ModuleNotFoundError:
        pytest.fail("workflow modules are not implemented")


def official_evidence(models, ticker: str = "AAPL"):
    published = datetime(2026, 7, 25, 8, tzinfo=UTC)
    return models.EvidenceItem(
        evidence_id=f"ev-{ticker.lower()}",
        market="US" if ticker == "AAPL" else "CN",
        ticker_or_scope=ticker,
        source_tier="S1",
        source_name="SEC EDGAR" if ticker == "AAPL" else "巨潮资讯",
        source_kind="filing",
        title="Quarterly filing",
        url="https://example.com/filing",
        published_at=published,
        available_as_of=published,
        retrieved_at=datetime(2026, 7, 28, 8, tzinfo=UTC),
        content_hash="f" * 64,
        claim_type="verified_fact",
        license_scope="personal",
    )


def test_daily_workflow_only_runs_intelligence_agents() -> None:
    models, workflows = workflow_modules()
    engine = workflows.WorkflowEngine()
    context = workflows.WorkflowContext(
        kind="daily_intelligence",
        analysis_as_of=datetime(2026, 7, 28, 9, tzinfo=UTC),
        portfolio_markets=("CN", "US"),
        evidence=[official_evidence(models)],
    )

    result = engine.run(context)

    assert result.run.activated_agent_ids == ["management_voice", "news_macro"]
    assert result.recommendation is None
    assert "cio" not in result.run.activated_agent_ids


def test_weekly_workflow_routes_markets_and_conditional_agents() -> None:
    models, workflows = workflow_modules()
    engine = workflows.WorkflowEngine()
    context = workflows.WorkflowContext(
        kind="weekly_review",
        analysis_as_of=datetime(2026, 7, 28, 9, tzinfo=UTC),
        portfolio_markets=("CN", "US"),
        evidence=[official_evidence(models)],
        has_new_earnings=True,
        abnormal_market=False,
    )

    result = engine.run(context)

    activated = set(result.run.activated_agent_ids)
    assert {"wealth_planner", "investment_strategist", "cn_equity_analyst"} <= activated
    assert {"us_equity_analyst", "earnings_interpreter", "cio"} <= activated
    assert {"risk_aggressive", "risk_conservative", "risk_neutral"} <= activated
    assert "market_technical" not in activated
    assert "sentiment" not in activated
    assert result.recommendation.scope == "portfolio"


def test_security_research_runs_debate_risk_and_cio() -> None:
    models, workflows = workflow_modules()
    engine = workflows.WorkflowEngine()
    context = workflows.WorkflowContext(
        kind="security_research",
        target="AAPL",
        market="US",
        analysis_as_of=datetime(2026, 7, 28, 9, tzinfo=UTC),
        evidence=[official_evidence(models)],
    )

    result = engine.run(context)

    activated = result.run.activated_agent_ids
    assert "us_equity_analyst" in activated
    assert "cn_equity_analyst" not in activated
    assert activated.index("bull_researcher") < activated.index("research_judge")
    assert activated.index("research_judge") < activated.index("risk_neutral")
    assert activated[-1] == "cio"
    assert result.recommendation.target == "AAPL"


def test_historical_run_disables_requested_current_sentiment() -> None:
    models, workflows = workflow_modules()
    engine = workflows.WorkflowEngine()
    historical = workflows.WorkflowContext(
        kind="security_research",
        target="AAPL",
        market="US",
        analysis_as_of=datetime(2025, 7, 28, 9, tzinfo=UTC),
        evidence=[],
        include_sentiment=True,
        historical=True,
    )
    current = historical.model_copy(
        update={
            "analysis_as_of": datetime(2026, 7, 28, 9, tzinfo=UTC),
            "historical": False,
        }
    )

    historical_result = engine.run(historical)
    current_result = engine.run(current)

    assert "sentiment" not in historical_result.run.activated_agent_ids
    assert "sentiment" in current_result.run.activated_agent_ids


def test_agent_failure_preserves_partial_findings_and_degrades_run() -> None:
    models, workflows = workflow_modules()
    engine = workflows.WorkflowEngine()
    context = workflows.WorkflowContext(
        kind="security_research",
        target="AAPL",
        market="US",
        analysis_as_of=datetime(2026, 7, 28, 9, tzinfo=UTC),
        evidence=[official_evidence(models)],
        fail_agents=("earnings_interpreter",),
    )

    result = engine.run(context)

    failed = next(
        finding for finding in result.findings if finding.agent_id == "earnings_interpreter"
    )
    assert failed.status == "failed"
    assert result.run.status == "degraded"
    assert result.recommendation is not None
    assert "earnings_interpreter failed" in result.run.error_messages


def test_security_research_uses_configured_external_runtime() -> None:
    models, workflows = workflow_modules()

    class FakeRuntime:
        def execute(self, context, evidence):
            assert context.target == "AAPL"
            assert [item.evidence_id for item in evidence] == ["ev-aapl"]
            return workflows.ExternalResearchResult(
                summaries={
                    "fundamentals_valuation": "LLM reviewed cash-flow quality.",
                    "bull_researcher": "LLM bull case.",
                    "bear_researcher": "LLM bear case.",
                    "research_judge": "LLM conditional verdict.",
                }
            )

    engine = workflows.WorkflowEngine(external_runtime=FakeRuntime())
    context = workflows.WorkflowContext(
        kind="security_research",
        target="AAPL",
        market="US",
        analysis_as_of=datetime(2026, 7, 28, 9, tzinfo=UTC),
        evidence=[official_evidence(models)],
    )

    result = engine.run(context)

    fundamentals = next(
        finding for finding in result.findings if finding.agent_id == "fundamentals_valuation"
    )
    assert fundamentals.summary == "LLM reviewed cash-flow quality."
    assert fundamentals.evidence_ids == ["ev-aapl"]


def test_external_runtime_is_not_called_without_eligible_evidence() -> None:
    _, workflows = workflow_modules()

    class FailingIfCalledRuntime:
        def execute(self, context, evidence):
            raise AssertionError("runtime must not run without governed evidence")

    engine = workflows.WorkflowEngine(external_runtime=FailingIfCalledRuntime())
    context = workflows.WorkflowContext(
        kind="security_research",
        target="AAPL",
        market="US",
        analysis_as_of=datetime(2026, 7, 28, 9, tzinfo=UTC),
        evidence=[],
    )

    result = engine.run(context)

    assert result.run.status == "degraded"
    assert "external_runtime" not in " ".join(result.run.error_messages)
    assert any(finding.status == "no_data" for finding in result.findings)


def test_external_runtime_failure_is_explicit_and_preserves_workflow() -> None:
    models, workflows = workflow_modules()

    class BrokenRuntime:
        def execute(self, context, evidence):
            raise RuntimeError("provider unavailable")

    engine = workflows.WorkflowEngine(external_runtime=BrokenRuntime())
    context = workflows.WorkflowContext(
        kind="security_research",
        target="AAPL",
        market="US",
        analysis_as_of=datetime(2026, 7, 28, 9, tzinfo=UTC),
        evidence=[official_evidence(models)],
    )

    result = engine.run(context)

    assert result.recommendation is not None
    assert result.run.status == "degraded"
    assert "external_runtime failed: provider unavailable" in result.run.error_messages
