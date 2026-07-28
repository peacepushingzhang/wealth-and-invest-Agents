from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime, timedelta
from typing import Any

from wealthpilot.domain.models import EvidenceItem
from wealthpilot.providers.base import ProviderRequest, ProviderResult, ProviderSuccess, no_data


class YFinanceProvider:
    provider_id = "yfinance"

    def __init__(self, *, loader: Any | None = None, max_staleness_days: int = 5) -> None:
        self._loader = loader or self._load_history
        self._max_staleness_days = max_staleness_days

    @staticmethod
    def _load_history(ticker: str, start: str, end: str):
        import yfinance

        return yfinance.Ticker(ticker).history(start=start, end=end, auto_adjust=False)

    @staticmethod
    def _records(history: Any) -> list[dict[str, Any]]:
        if isinstance(history, list):
            return history
        if getattr(history, "empty", False):
            return []
        frame = history.reset_index()
        frame.columns = [str(column).lower() for column in frame.columns]
        return frame.to_dict("records")

    def fetch(self, request: ProviderRequest) -> ProviderResult:
        start_date = (request.analysis_as_of.date() - timedelta(days=45)).isoformat()
        end_date = (request.analysis_as_of.date() + timedelta(days=1)).isoformat()
        try:
            records = self._records(
                self._loader(request.ticker_or_scope, start_date, end_date)
            )
        except Exception as exc:
            return no_data(
                provider=self.provider_id,
                reason="provider_error",
                message=f"yfinance request failed: {exc}",
                as_of=request.analysis_as_of,
                retryable=True,
            )
        if not records:
            return no_data(
                provider=self.provider_id,
                reason="not_found",
                message="No yfinance history was returned",
                as_of=request.analysis_as_of,
                retryable=False,
            )

        def row_date(row: dict[str, Any]) -> date:
            value = row.get("date") or row.get("datetime")
            if isinstance(value, datetime):
                return value.date()
            if isinstance(value, date):
                return value
            return date.fromisoformat(str(value)[:10])

        latest = max(records, key=row_date)
        latest_date = row_date(latest)
        if (request.analysis_as_of.date() - latest_date).days > self._max_staleness_days:
            return no_data(
                provider=self.provider_id,
                reason="stale_data",
                message=f"Latest bar is {latest_date.isoformat()}",
                as_of=request.analysis_as_of,
                retryable=True,
            )
        raw = json.dumps(latest, sort_keys=True, default=str)
        published_at = datetime.combine(latest_date, datetime.min.time(), tzinfo=UTC)
        close_value = latest.get("close", latest.get("Close"))
        volume_value = latest.get("volume", latest.get("Volume", 0))
        evidence = EvidenceItem(
            market=request.market,
            ticker_or_scope=request.ticker_or_scope,
            source_tier="S3",
            source_name="Yahoo Finance via yfinance",
            source_kind="market_data",
            title=f"{request.ticker_or_scope} verified market snapshot",
            url=f"https://finance.yahoo.com/quote/{request.ticker_or_scope}",
            published_at=published_at,
            available_as_of=published_at,
            retrieved_at=datetime.now(UTC),
            content_hash=hashlib.sha256(raw.encode()).hexdigest(),
            claim_type="derived_metric",
            parsed_metrics={
                "trade_date": latest_date.isoformat(),
                "close": float(close_value),
                "volume": float(volume_value),
            },
            license_scope="personal",
        )
        return ProviderSuccess(provider=self.provider_id, evidence=[evidence])

