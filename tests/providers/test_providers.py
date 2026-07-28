from datetime import UTC, datetime
from importlib import import_module

import pytest


def provider_modules():
    names = [
        "wealthpilot.providers.base",
        "wealthpilot.providers.manual",
        "wealthpilot.providers.sec",
        "wealthpilot.providers.fred",
        "wealthpilot.providers.tushare_provider",
        "wealthpilot.providers.yfinance_provider",
    ]
    try:
        return [import_module(name) for name in names]
    except ModuleNotFoundError:
        pytest.fail("provider modules are not implemented")


class FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def json(self) -> dict:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeHttpClient:
    def __init__(self, response: FakeResponse):
        self.response = response
        self.last_params: dict | None = None
        self.last_headers: dict | None = None

    def get(self, _url: str, *, params: dict | None = None, headers: dict | None = None):
        self.last_params = params
        self.last_headers = headers
        return self.response


def request(base, **overrides):
    values = {
        "market": "US",
        "ticker_or_scope": "AAPL",
        "analysis_as_of": datetime(2026, 7, 28, 20, tzinfo=UTC),
        "options": {},
    }
    values.update(overrides)
    return base.ProviderRequest(**values)


def test_manual_official_document_is_hashed_and_classified() -> None:
    base, manual, *_ = provider_modules()
    provider = manual.ManualDocumentProvider()
    document = manual.ManualDocument(
        market="CN",
        ticker_or_scope="600519",
        source_tier="S1",
        source_name="巨潮资讯",
        source_kind="filing",
        title="2025 年年度报告",
        url="https://www.cninfo.com.cn/example.pdf",
        published_at=datetime(2026, 3, 28, 18, tzinfo=UTC),
        available_as_of=datetime(2026, 3, 28, 18, tzinfo=UTC),
        raw_text="贵州茅台 2025 年年度报告原文",
        claim_type="verified_fact",
        license_scope="personal",
    )

    result = provider.ingest(
        document,
        retrieved_at=datetime(2026, 7, 28, 20, tzinfo=UTC),
    )

    assert isinstance(result, base.ProviderSuccess)
    assert result.provider == "manual_official"
    assert len(result.evidence[0].content_hash) == 64
    assert result.evidence[0].source_tier == "S1"


def test_sec_provider_converts_complete_submission_payload_to_s1_evidence() -> None:
    base, _, sec, *_ = provider_modules()
    payload = {
        "cik": "320193",
        "name": "Apple Inc.",
        "tickers": ["AAPL"],
        "filings": {
            "recent": {
                "accessionNumber": ["0000320193-26-000079"],
                "filingDate": ["2026-07-25"],
                "reportDate": ["2026-06-28"],
                "form": ["10-Q"],
                "primaryDocument": ["aapl-20260628.htm"],
            }
        },
    }
    client = FakeHttpClient(FakeResponse(payload))
    provider = sec.SecEdgarProvider(user_agent="WealthPilot test test@example.com", client=client)

    result = provider.fetch(request(base, options={"cik": "0000320193"}))

    assert isinstance(result, base.ProviderSuccess)
    assert result.evidence[0].claim_type == "verified_fact"
    assert result.evidence[0].source_name == "SEC EDGAR"
    assert "000032019326000079" in str(result.evidence[0].url)
    assert client.last_headers == {"User-Agent": "WealthPilot test test@example.com"}


def test_fred_provider_uses_analysis_date_as_realtime_vintage() -> None:
    base, _, _, fred, *_ = provider_modules()
    payload = {
        "observations": [
            {
                "realtime_start": "2026-07-28",
                "realtime_end": "2026-07-28",
                "date": "2026-06-01",
                "value": "2.7",
            }
        ]
    }
    client = FakeHttpClient(FakeResponse(payload))
    provider = fred.FredProvider(api_key="fred-test", client=client)

    result = provider.fetch(request(base, ticker_or_scope="CPIAUCSL", options={}))

    assert isinstance(result, base.ProviderSuccess)
    assert client.last_params["realtime_start"] == "2026-07-28"
    assert client.last_params["realtime_end"] == "2026-07-28"
    assert result.evidence[0].parsed_metrics["latest_value"] == 2.7


def test_tushare_missing_token_returns_explicit_no_data() -> None:
    base, _, _, _, tushare_provider, _ = provider_modules()
    provider = tushare_provider.TushareProvider(token="")

    result = provider.fetch(
        request(base, market="CN", ticker_or_scope="600519.SH", options={})
    )

    assert result.status == "no_data"
    assert result.provider == "tushare"
    assert result.reason == "authentication_required"
    assert result.retryable is True


def test_yfinance_rejects_stale_history() -> None:
    base, _, _, _, _, yfinance_provider = provider_modules()

    def stale_loader(_ticker: str, _start: str, _end: str):
        return [{"date": "2026-07-10", "close": 210.0, "volume": 1000}]

    provider = yfinance_provider.YFinanceProvider(loader=stale_loader, max_staleness_days=5)

    result = provider.fetch(request(base, ticker_or_scope="AAPL", options={}))

    assert result.status == "no_data"
    assert result.reason == "stale_data"


def test_router_does_not_silently_use_fallback() -> None:
    base, *_ = provider_modules()

    class AlwaysNoData:
        provider_id = "primary"

        def fetch(self, req):
            return base.no_data(
                provider=self.provider_id,
                reason="provider_error",
                message="primary failed",
                as_of=req.analysis_as_of,
                retryable=True,
            )

    class WorkingFallback:
        provider_id = "fallback"

        def fetch(self, req):
            return base.ProviderSuccess(provider=self.provider_id, evidence=[])

    router = base.ProviderRouter(
        providers={"primary": AlwaysNoData(), "fallback": WorkingFallback()},
        fallback_chains={"primary": ("fallback",)},
    )
    req = request(base)

    without_fallback = router.fetch("primary", req, allow_fallback=False)
    with_fallback = router.fetch("primary", req, allow_fallback=True)

    assert without_fallback.provider == "primary"
    assert with_fallback.provider == "fallback"

