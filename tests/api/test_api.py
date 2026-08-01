from datetime import UTC, datetime
from importlib import import_module
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def api_modules():
    try:
        return import_module("wealthpilot.api"), import_module("wealthpilot.storage")
    except ModuleNotFoundError:
        pytest.fail("API modules are not implemented")


def client(tmp_path: Path) -> TestClient:
    api, storage = api_modules()
    store = storage.StoreFactory(tmp_path).for_mode("demo")
    return TestClient(api.create_app(store=store, mode="demo"))


def live_client(tmp_path: Path, *, providers=None) -> TestClient:
    api, storage = api_modules()
    store = storage.StoreFactory(tmp_path).for_mode("live")
    return TestClient(
        api.create_app(store=store, mode="live", providers=providers)
    )


def ips_payload() -> dict:
    return {
        "risk_score": 3,
        "investment_horizon_years": 10,
        "emergency_fund_months": 9,
        "target_allocations": {"equity": 0.7, "cash": 0.3},
        "rebalance_band": 0.05,
    }


def portfolio_payload() -> dict:
    return {
        "as_of": "2026-07-28T16:00:00+00:00",
        "base_currency": "CNY",
        "holdings": [
            {
                "ticker": "AAPL",
                "name": "Apple",
                "market": "US",
                "asset_type": "equity",
                "quantity": 10,
                "market_value": 2200,
                "currency": "USD",
            }
        ],
        "cash": 800,
    }


def evidence_payload() -> dict:
    return {
        "market": "US",
        "ticker_or_scope": "AAPL",
        "source_tier": "S1",
        "source_name": "SEC EDGAR",
        "source_kind": "filing",
        "title": "Apple 10-Q",
        "url": "https://www.sec.gov/example",
        "published_at": "2026-07-25T08:00:00+00:00",
        "available_as_of": "2026-07-25T08:00:00+00:00",
        "raw_text": "Apple quarterly filing source text",
        "claim_type": "verified_fact",
        "license_scope": "personal",
        "retrieved_at": "2026-07-28T08:00:00+00:00",
    }


def test_ips_and_portfolio_round_trip(tmp_path: Path) -> None:
    http = client(tmp_path)

    ips_response = http.post("/profiles/ips", json=ips_payload())
    portfolio_response = http.post("/portfolio/import", json=portfolio_payload())

    assert ips_response.status_code == 201
    assert http.get("/profiles/ips").json()["risk_score"] == 3
    assert portfolio_response.status_code == 201
    assert http.get("/portfolio/current").json()["total_value"] == 3000


def test_csv_portfolio_import(tmp_path: Path) -> None:
    http = client(tmp_path)
    csv_data = (
        "ticker,name,market,asset_type,quantity,market_value,currency,cost_basis\n"
        "510300,沪深300ETF,ETF,etf,1000,4200,CNY,3900\n"
    )

    response = http.post(
        "/portfolio/import/csv",
        params={"as_of": "2026-07-28T16:00:00+00:00", "cash": 800},
        files={"file": ("portfolio.csv", csv_data, "text/csv")},
    )

    assert response.status_code == 201
    assert response.json()["total_value"] == 5000
    assert response.json()["holdings"][0]["ticker"] == "510300"


def test_agents_endpoint_exposes_registry_contracts(tmp_path: Path) -> None:
    response = client(tmp_path).get("/agents")

    assert response.status_code == 200
    assert len(response.json()) == 18
    assert response.json()[0]["input_contract"] == "RunContext"


def test_manual_evidence_and_security_run_are_persisted(tmp_path: Path) -> None:
    http = client(tmp_path)
    http.post("/portfolio/import", json=portfolio_payload())
    evidence_response = http.post("/evidence/manual", json=evidence_payload())
    run_response = http.post(
        "/runs/security-research",
        json={
            "target": "AAPL",
            "market": "US",
            "analysis_as_of": "2026-07-28T09:00:00+00:00",
        },
    )

    assert evidence_response.status_code == 201
    assert run_response.status_code == 201
    run_body = run_response.json()
    assert run_body["run"]["target"] == "AAPL"
    assert run_body["recommendation"]["grade"] == "watch"
    persisted = http.get(f"/runs/{run_body['run']['run_id']}")
    assert persisted.status_code == 200
    assert persisted.json()["run"]["run_id"] == run_body["run"]["run_id"]


def test_duplicate_manual_evidence_returns_existing_record(tmp_path: Path) -> None:
    http = client(tmp_path)

    first = http.post("/evidence/manual", json=evidence_payload())
    duplicate = http.post("/evidence/manual", json=evidence_payload())

    assert first.status_code == 201
    assert duplicate.status_code == 201
    assert duplicate.json()["evidence_id"] == first.json()["evidence_id"]


def test_decision_creates_reviewable_record(tmp_path: Path) -> None:
    http = client(tmp_path)
    http.post("/evidence/manual", json=evidence_payload())
    run = http.post(
        "/runs/security-research",
        json={
            "target": "AAPL",
            "market": "US",
            "analysis_as_of": "2026-07-28T09:00:00+00:00",
        },
    ).json()
    recommendation_id = run["recommendation"]["recommendation_id"]

    decision = http.post(
        "/decisions",
        json={
            "recommendation_id": recommendation_id,
            "recorded_at": "2026-07-28T10:00:00+00:00",
            "user_action": "deferred",
            "rationale": "等待下一次正式财报。",
        },
    )
    review = http.get(f"/reviews/{decision.json()['decision_id']}")

    assert decision.status_code == 201
    assert review.status_code == 200
    assert review.json()["status"] == "pending_outcome"


def test_live_query_endpoints_return_persisted_records(tmp_path: Path) -> None:
    http = client(tmp_path)
    evidence = http.post("/evidence/manual", json=evidence_payload()).json()
    run = http.post(
        "/runs/security-research",
        json={
            "target": "AAPL",
            "market": "US",
            "analysis_as_of": "2026-07-28T09:00:00+00:00",
        },
    ).json()
    decision = http.post(
        "/decisions",
        json={
            "recommendation_id": run["recommendation"]["recommendation_id"],
            "recorded_at": "2026-07-28T10:00:00+00:00",
            "user_action": "deferred",
            "rationale": "等待下一次正式财报。",
        },
    ).json()

    evidence_list = http.get("/evidence", params={"limit": 10})
    run_list = http.get(
        "/runs",
        params={"kind": "security_research", "limit": 10},
    )
    decision_list = http.get("/decisions", params={"limit": 10})
    recommendation = http.get(
        f"/recommendations/{run['recommendation']['recommendation_id']}"
    )

    assert evidence_list.status_code == 200
    assert evidence_list.json()[0]["evidence_id"] == evidence["evidence_id"]
    assert run_list.status_code == 200
    assert run_list.json()[0]["run"]["run_id"] == run["run"]["run_id"]
    assert decision_list.status_code == 200
    assert decision_list.json()[0]["decision_id"] == decision["decision_id"]
    assert recommendation.status_code == 200
    assert recommendation.json()["target"] == "AAPL"


def test_browser_client_origin_is_allowed(tmp_path: Path) -> None:
    response = client(tmp_path).options(
        "/portfolio/current",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_health_reports_demo_mode(tmp_path: Path) -> None:
    response = client(tmp_path).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "mode": "demo"}


def test_integration_status_never_exposes_secret_values(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("WEALTHPILOT_AGENT_RUNTIME", "deterministic")
    monkeypatch.setenv("FRED_API_KEY", "super-secret-fred-value")
    monkeypatch.setenv("TUSHARE_TOKEN", "super-secret-tushare-value")

    response = client(tmp_path).get("/integrations/status")

    assert response.status_code == 200
    body = response.json()
    assert body["runtime"]["runtime_id"] == "deterministic"
    assert body["runtime"]["ready"] is True
    sources = {item["provider_id"]: item for item in body["providers"]}
    assert sources["fred"]["configured"] is True
    assert sources["tushare"]["configured"] is True
    serialized = response.text
    assert "super-secret-fred-value" not in serialized
    assert "super-secret-tushare-value" not in serialized


def test_tradingagents_runtime_status_reports_missing_repository(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("WEALTHPILOT_AGENT_RUNTIME", "tradingagents")
    monkeypatch.setenv("TRADINGAGENTS_PATH", str(tmp_path / "missing"))
    monkeypatch.setenv("TRADINGAGENTS_LLM_PROVIDER", "openai")
    monkeypatch.setenv("TRADINGAGENTS_DEEP_THINK_LLM", "deep")
    monkeypatch.setenv("TRADINGAGENTS_QUICK_THINK_LLM", "quick")
    monkeypatch.setenv("OPENAI_API_KEY", "configured-but-hidden")

    response = client(tmp_path).get("/integrations/status")

    assert response.status_code == 200
    assert response.json()["runtime"] == {
        "runtime_id": "tradingagents",
        "configured": True,
        "available": False,
        "ready": False,
        "detail": "repository_not_found",
        "version": None,
    }


def test_demo_mode_blocks_external_provider_fetch(tmp_path: Path) -> None:
    response = client(tmp_path).post(
        "/providers/yfinance/fetch",
        json={
            "market": "US",
            "ticker_or_scope": "AAPL",
            "analysis_as_of": "2026-07-28T09:00:00+00:00",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "External providers are disabled in demo mode"


def test_live_provider_fetch_persists_governed_evidence(tmp_path: Path) -> None:
    models = import_module("wealthpilot.domain.models")
    provider_base = import_module("wealthpilot.providers.base")

    class FakeProvider:
        provider_id = "fake_official"

        def fetch(self, request):
            published = datetime(2026, 7, 25, 8, tzinfo=UTC)
            return provider_base.ProviderSuccess(
                provider=self.provider_id,
                evidence=[
                    models.EvidenceItem(
                        market=request.market,
                        ticker_or_scope=request.ticker_or_scope,
                        source_tier="S1",
                        source_name="Official test source",
                        source_kind="filing",
                        title="Official filing",
                        url="https://example.com/official-filing",
                        published_at=published,
                        available_as_of=published,
                        retrieved_at=request.analysis_as_of,
                        content_hash="a" * 64,
                        claim_type="verified_fact",
                        license_scope="personal",
                    )
                ],
            )

    http = live_client(tmp_path, providers={"fake_official": FakeProvider()})

    response = http.post(
        "/providers/fake_official/fetch",
        json={
            "market": "US",
            "ticker_or_scope": "AAPL",
            "analysis_as_of": "2026-07-28T09:00:00+00:00",
        },
    )

    assert response.status_code == 201
    evidence_id = response.json()["evidence"][0]["evidence_id"]
    assert http.get(f"/evidence/{evidence_id}").status_code == 200


def test_live_provider_fetch_rejects_unknown_provider(tmp_path: Path) -> None:
    response = live_client(tmp_path, providers={}).post(
        "/providers/unknown/fetch",
        json={
            "market": "US",
            "ticker_or_scope": "AAPL",
            "analysis_as_of": "2026-07-28T09:00:00+00:00",
        },
    )

    assert response.status_code == 404
