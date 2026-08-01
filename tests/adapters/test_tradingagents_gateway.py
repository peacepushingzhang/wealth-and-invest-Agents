from datetime import date
from importlib import import_module
from pathlib import Path

import pytest


def gateway_module():
    try:
        return import_module("wealthpilot.adapters.tradingagents")
    except ModuleNotFoundError:
        pytest.fail("TradingAgents gateway is not implemented")


def test_gateway_reports_missing_repository_without_raising(tmp_path: Path) -> None:
    gateway = gateway_module().TradingAgentsGateway(tmp_path / "missing")

    health = gateway.health()

    assert health.available is False
    assert health.reason == "repository_not_found"


def test_gateway_recognizes_compatible_tradingagents_repository(tmp_path: Path) -> None:
    repository = tmp_path / "TradingAgents"
    package = repository / "tradingagents"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (repository / "pyproject.toml").write_text(
        '[project]\nversion = "0.3.1"\n',
        encoding="utf-8",
    )
    gateway = gateway_module().TradingAgentsGateway(repository)

    health = gateway.health()

    assert health.available is True
    assert health.version == "0.3.1"
    assert health.reason is None


def test_gateway_runs_security_research_with_explicit_config(tmp_path: Path) -> None:
    repository = tmp_path / "TradingAgents"
    package = repository / "tradingagents"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (repository / "pyproject.toml").write_text(
        '[project]\nversion = "0.3.1"\n',
        encoding="utf-8",
    )
    calls: dict[str, object] = {}

    class FakeGraph:
        def __init__(self, *, selected_analysts, debug, config):
            calls["selected_analysts"] = selected_analysts
            calls["debug"] = debug
            calls["config"] = config

        def propagate(self, target, trade_date):
            calls["propagate"] = (target, trade_date)
            return (
                {
                    "market_report": "Market evidence",
                    "news_report": "News evidence",
                    "fundamentals_report": "Fundamental evidence",
                    "investment_debate_state": {
                        "bull_history": "BUY NOW because the bull case is strong",
                        "bear_history": "Bear case",
                        "judge_decision": "Judge verdict",
                    },
                    "risk_debate_state": {
                        "aggressive_history": "Aggressive view",
                        "conservative_history": "Conservative view",
                        "neutral_history": "Neutral view",
                    },
                    "final_trade_decision": "Conditional conclusion",
                },
                {"signal": "HOLD", "confidence": 0.7},
            )

    module = gateway_module()
    gateway = module.TradingAgentsGateway(repository)
    settings = module.TradingAgentsSettings(
        llm_provider="openai_compatible",
        deep_think_llm="local-reasoner",
        quick_think_llm="local-fast",
        backend_url="http://127.0.0.1:1234/v1",
        state_dir=tmp_path / "state",
    )

    result = gateway.run_security_research(
        target="AAPL",
        trade_date=date(2026, 7, 28),
        include_sentiment=False,
        settings=settings,
        graph_class=FakeGraph,
        default_config={"max_recur_limit": 100},
    )

    assert calls["selected_analysts"] == ("market", "news", "fundamentals")
    assert calls["propagate"] == ("AAPL", "2026-07-28")
    assert calls["config"]["llm_provider"] == "openai_compatible"
    assert calls["config"]["results_dir"] == str(tmp_path / "state" / "results")
    assert result.sections["fundamentals_valuation"] == "Fundamental evidence"
    assert result.sections["research_judge"] == "Judge verdict"
    assert "BUY NOW" not in result.sections["bull_researcher"]
    assert "[direction removed]" in result.sections["bull_researcher"]
    assert "cio" not in result.sections
    assert result.decision == {"signal": "HOLD", "confidence": 0.7}


def test_gateway_rejects_execution_when_repository_is_missing(tmp_path: Path) -> None:
    module = gateway_module()
    gateway = module.TradingAgentsGateway(tmp_path / "missing")

    with pytest.raises(RuntimeError, match="repository_not_found"):
        gateway.run_security_research(
            target="AAPL",
            trade_date=date(2026, 7, 28),
            include_sentiment=False,
            settings=module.TradingAgentsSettings(
                llm_provider="openai",
                deep_think_llm="deep",
                quick_think_llm="quick",
                state_dir=tmp_path / "state",
            ),
        )
