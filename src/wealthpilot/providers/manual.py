from __future__ import annotations

import hashlib
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from wealthpilot.domain.models import ClaimType, EvidenceItem, LicenseScope, Market, SourceTier
from wealthpilot.providers.base import ProviderSuccess


class ManualDocument(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    market: Market
    ticker_or_scope: str
    source_tier: SourceTier
    source_name: str
    source_kind: str
    title: str
    url: str
    speaker: str | None = None
    fiscal_period_end: date | None = None
    published_at: datetime
    available_as_of: datetime
    raw_text: str = Field(min_length=1)
    claim_type: ClaimType
    license_scope: LicenseScope
    conflict_key: str | None = None


class ManualDocumentProvider:
    provider_id = "manual_official"

    def ingest(self, document: ManualDocument, *, retrieved_at: datetime) -> ProviderSuccess:
        content_hash = hashlib.sha256(document.raw_text.encode("utf-8")).hexdigest()
        evidence = EvidenceItem(
            market=document.market,
            ticker_or_scope=document.ticker_or_scope,
            source_tier=document.source_tier,
            source_name=document.source_name,
            source_kind=document.source_kind,
            title=document.title,
            url=document.url,
            speaker=document.speaker,
            fiscal_period_end=document.fiscal_period_end,
            published_at=document.published_at,
            available_as_of=document.available_as_of,
            retrieved_at=retrieved_at,
            content_hash=content_hash,
            claim_type=document.claim_type,
            license_scope=document.license_scope,
            content_excerpt=document.raw_text[:2000],
            conflict_key=document.conflict_key,
        )
        return ProviderSuccess(provider=self.provider_id, evidence=[evidence])
