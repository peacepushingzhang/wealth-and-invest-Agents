from importlib import import_module

import pytest

EXPECTED_AGENT_IDS = {
    "wealth_planner",
    "investment_strategist",
    "cn_equity_analyst",
    "us_equity_analyst",
    "fundamentals_valuation",
    "earnings_interpreter",
    "management_voice",
    "news_macro",
    "market_technical",
    "sentiment",
    "bull_researcher",
    "bear_researcher",
    "research_judge",
    "risk_aggressive",
    "risk_conservative",
    "risk_neutral",
    "cio",
    "reviewer",
}


def registry_module():
    try:
        return import_module("wealthpilot.agents.registry")
    except ModuleNotFoundError:
        pytest.fail("wealthpilot.agents.registry is not implemented")


def test_registry_contains_stable_unique_agent_ids() -> None:
    registry = registry_module()

    assert set(registry.AGENT_REGISTRY) == EXPECTED_AGENT_IDS
    assert len(registry.list_agents()) == 18


def test_market_analysts_are_scoped_to_their_markets() -> None:
    registry = registry_module()

    assert registry.get_agent("cn_equity_analyst").markets == ("CN",)
    assert registry.get_agent("us_equity_analyst").markets == ("US",)


def test_management_voice_cannot_promote_management_claims() -> None:
    registry = registry_module()
    agent = registry.get_agent("management_voice")

    assert agent.evidence_tiers == ("S1", "S2")
    assert "不得把管理层主张标记为 verified_fact" in agent.non_goals


def test_sentiment_is_not_enabled_in_historical_or_weekly_default_runs() -> None:
    registry = registry_module()
    agent = registry.get_agent("sentiment")

    assert agent.default_workflows == ()
    assert agent.evidence_tiers == ("S5",)


def test_unknown_agent_id_is_rejected() -> None:
    registry = registry_module()

    with pytest.raises(KeyError, match="unknown agent"):
        registry.get_agent("market_oracle")
