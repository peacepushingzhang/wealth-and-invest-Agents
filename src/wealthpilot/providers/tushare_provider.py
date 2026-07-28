from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any

from wealthpilot.domain.models import EvidenceItem
from wealthpilot.providers.base import ProviderRequest, ProviderResult, ProviderSuccess, no_data


class TushareProvider:
    provider_id = "tushare"

    def __init__(self, *, token: str, client: Any | None = None) -> None:
        self._token = token.strip()
        self._client = client

    def fetch(self, request: ProviderRequest) -> ProviderResult:
        if not self._token:
            return no_data(
                provider=self.provider_id,
                reason="authentication_required",
                message="TUSHARE_TOKEN is not configured",
                as_of=request.analysis_as_of,
                retryable=True,
            )
        try:
            client = self._client
            if client is None:
                import tushare

                client = tushare.pro_api(self._token)
            end = request.analysis_as_of.strftime("%Y%m%d")
            start = (request.analysis_as_of - timedelta(days=45)).strftime("%Y%m%d")
            frame = client.daily(
                ts_code=request.ticker_or_scope,
                start_date=start,
                end_date=end,
            )
            records = frame.to_dict("records")
        except Exception as exc:
            return no_data(
                provider=self.provider_id,
                reason="provider_error",
                message=f"Tushare request failed: {exc}",
                as_of=request.analysis_as_of,
                retryable=True,
            )
        if not records:
            return no_data(
                provider=self.provider_id,
                reason="not_found",
                message="No Tushare daily bars were returned",
                as_of=request.analysis_as_of,
                retryable=False,
            )
        latest = sorted(records, key=lambda row: str(row["trade_date"]))[-1]
        raw = json.dumps(latest, sort_keys=True, default=str)
        published_at = datetime.strptime(str(latest["trade_date"]), "%Y%m%d").replace(tzinfo=UTC)
        evidence = EvidenceItem(
            market=request.market,
            ticker_or_scope=request.ticker_or_scope,
            source_tier="S3",
            source_name="Tushare",
            source_kind="market_data",
            title=f"{request.ticker_or_scope} daily market snapshot",
            url="https://tushare.pro/",
            published_at=published_at,
            available_as_of=published_at,
            retrieved_at=datetime.now(UTC),
            content_hash=hashlib.sha256(raw.encode()).hexdigest(),
            claim_type="derived_metric",
            parsed_metrics={
                "trade_date": str(latest["trade_date"]),
                "close": float(latest["close"]),
                "volume": float(latest.get("vol", 0)),
            },
            license_scope="personal",
        )
        return ProviderSuccess(provider=self.provider_id, evidence=[evidence])

