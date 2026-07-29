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
