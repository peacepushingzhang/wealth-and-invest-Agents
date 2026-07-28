from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any

import httpx

from wealthpilot.domain.models import EvidenceItem
from wealthpilot.providers.base import ProviderRequest, ProviderResult, ProviderSuccess, no_data


class FredProvider:
    provider_id = "fred"

    def __init__(self, *, api_key: str, client: Any | None = None) -> None:
        self._api_key = api_key.strip()
        self._client = client or httpx.Client(timeout=20)

    def fetch(self, request: ProviderRequest) -> ProviderResult:
        if not self._api_key:
            return no_data(
                provider=self.provider_id,
                reason="authentication_required",
                message="FRED_API_KEY is not configured",
                as_of=request.analysis_as_of,
                retryable=True,
            )
        cutoff = request.analysis_as_of.date().isoformat()
        params = {
            "api_key": self._api_key,
            "file_type": "json",
            "series_id": request.ticker_or_scope,
            "realtime_start": cutoff,
            "realtime_end": cutoff,
            "observation_end": cutoff,
            "sort_order": "desc",
            "limit": 24,
        }
        try:
            response = self._client.get(
                "https://api.stlouisfed.org/fred/series/observations",
                params=params,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception as exc:
            return no_data(
                provider=self.provider_id,
                reason="provider_error",
                message=f"FRED request failed: {exc}",
                as_of=request.analysis_as_of,
                retryable=True,
            )
        observations = [
            item for item in payload.get("observations", []) if item.get("value") not in (None, ".")
        ]
        if not observations:
            return no_data(
                provider=self.provider_id,
                reason="not_found",
                message="No FRED vintage observations were returned",
                as_of=request.analysis_as_of,
                retryable=False,
            )
        latest = observations[0]
        raw = json.dumps(payload, sort_keys=True)
        evidence = EvidenceItem(
            market="GLOBAL",
            ticker_or_scope=request.ticker_or_scope,
            source_tier="S1",
            source_name="FRED/ALFRED",
            source_kind="macro_vintage",
            title=f"{request.ticker_or_scope} historical vintage",
            url=f"https://fred.stlouisfed.org/series/{request.ticker_or_scope}",
            published_at=request.analysis_as_of,
            available_as_of=request.analysis_as_of,
            retrieved_at=datetime.now(UTC),
            content_hash=hashlib.sha256(raw.encode()).hexdigest(),
            claim_type="verified_fact",
            parsed_metrics={
                "observation_date": latest["date"],
                "latest_value": float(latest["value"]),
                "vintage_date": cutoff,
            },
            license_scope="personal",
        )
        return ProviderSuccess(provider=self.provider_id, evidence=[evidence])

