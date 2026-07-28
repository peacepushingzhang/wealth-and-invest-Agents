from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime, time
from typing import Any

import httpx

from wealthpilot.domain.models import EvidenceItem
from wealthpilot.providers.base import (
    ProviderRequest,
    ProviderResult,
    ProviderSuccess,
    no_data,
)


class SecEdgarProvider:
    provider_id = "sec_edgar"

    def __init__(self, *, user_agent: str, client: Any | None = None) -> None:
        self._user_agent = user_agent.strip()
        self._client = client or httpx.Client(timeout=20)

    def fetch(self, request: ProviderRequest) -> ProviderResult:
        if not self._user_agent:
            return no_data(
                provider=self.provider_id,
                reason="authentication_required",
                message="SEC_USER_AGENT is not configured",
                as_of=request.analysis_as_of,
                retryable=True,
            )
        cik = str(request.options.get("cik", "")).zfill(10)
        if not cik.strip("0"):
            return no_data(
                provider=self.provider_id,
                reason="unsupported",
                message="SEC CIK is required",
                as_of=request.analysis_as_of,
                retryable=False,
            )
        try:
            response = self._client.get(
                f"https://data.sec.gov/submissions/CIK{cik}.json",
                headers={"User-Agent": self._user_agent},
            )
            response.raise_for_status()
            payload = response.json()
        except Exception as exc:
            return no_data(
                provider=self.provider_id,
                reason="provider_error",
                message=f"SEC request failed: {exc}",
                as_of=request.analysis_as_of,
                retryable=True,
            )

        recent = payload.get("filings", {}).get("recent", {})
        required = ("accessionNumber", "filingDate", "reportDate", "form", "primaryDocument")
        if any(key not in recent for key in required):
            return no_data(
                provider=self.provider_id,
                reason="provider_error",
                message="SEC submission payload is incomplete",
                as_of=request.analysis_as_of,
                retryable=True,
            )

        retrieved_at = datetime.now(UTC)
        evidence: list[EvidenceItem] = []
        for accession, filing_date, report_date, form, primary_document in zip(
            *(recent[key] for key in required), strict=True
        ):
            published_at = datetime.combine(date.fromisoformat(filing_date), time.min, tzinfo=UTC)
            if published_at > request.analysis_as_of:
                continue
            accession_compact = accession.replace("-", "")
            url = (
                "https://www.sec.gov/Archives/edgar/data/"
                f"{int(cik)}/{accession_compact}/{primary_document}"
            )
            raw = json.dumps(
                {
                    "accession": accession,
                    "filing_date": filing_date,
                    "report_date": report_date,
                    "form": form,
                    "primary_document": primary_document,
                },
                sort_keys=True,
            )
            evidence.append(
                EvidenceItem(
                    market=request.market,
                    ticker_or_scope=request.ticker_or_scope,
                    source_tier="S1",
                    source_name="SEC EDGAR",
                    source_kind="filing",
                    title=f"{payload.get('name', request.ticker_or_scope)} {form}",
                    url=url,
                    fiscal_period_end=date.fromisoformat(report_date) if report_date else None,
                    published_at=published_at,
                    available_as_of=published_at,
                    retrieved_at=retrieved_at,
                    content_hash=hashlib.sha256(raw.encode()).hexdigest(),
                    claim_type="verified_fact",
                    parsed_metrics={"form": form},
                    license_scope="personal",
                )
            )
        if evidence:
            return ProviderSuccess(provider=self.provider_id, evidence=evidence)
        return no_data(
            provider=self.provider_id,
            reason="not_found",
            message="No SEC filings were available at the analysis cutoff",
            as_of=request.analysis_as_of,
            retryable=False,
        )

