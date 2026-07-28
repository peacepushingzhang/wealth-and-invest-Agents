from datetime import UTC, datetime
from importlib import import_module
from pathlib import Path

import pytest


def storage_module():
    try:
        return import_module("wealthpilot.storage")
    except ModuleNotFoundError:
        pytest.fail("wealthpilot.storage is not implemented")


def portfolio_payload() -> dict:
    return {
        "as_of": datetime(2026, 7, 28, 16, tzinfo=UTC),
        "base_currency": "CNY",
        "holdings": [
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
        "cash": 800,
    }


def test_store_round_trips_latest_portfolio(tmp_path: Path) -> None:
    storage = storage_module()
    models = import_module("wealthpilot.domain.models")
    store = storage.StoreFactory(tmp_path).for_mode("demo")
    snapshot = models.PortfolioSnapshot(**portfolio_payload())

    store.save_portfolio(snapshot)
    loaded = store.get_latest_portfolio()

    assert loaded == snapshot
    assert loaded.total_value == 5000


def test_live_and_demo_stores_cannot_cross_read(tmp_path: Path) -> None:
    storage = storage_module()
    models = import_module("wealthpilot.domain.models")
    factory = storage.StoreFactory(tmp_path)
    live = factory.for_mode("live")
    demo = factory.for_mode("demo")

    live.save_portfolio(models.PortfolioSnapshot(**portfolio_payload()))

    assert live.database_path != demo.database_path
    assert live.get_latest_portfolio() is not None
    assert demo.get_latest_portfolio() is None

