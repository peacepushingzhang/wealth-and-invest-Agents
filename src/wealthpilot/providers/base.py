from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from wealthpilot.domain.models import EvidenceItem, Market, NoData


class ProviderRequest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    market: Market
    ticker_or_scope: str = Field(min_length=1)
    analysis_as_of: datetime
    options: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_as_of(self) -> ProviderRequest:
        if self.analysis_as_of.tzinfo is None or self.analysis_as_of.utcoffset() is None:
            raise ValueError("analysis_as_of must be timezone-aware")
        return self


class ProviderSuccess(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    status: Literal["success"] = "success"
    provider: str
    evidence: list[EvidenceItem]


ProviderResult = ProviderSuccess | NoData


class EvidenceProvider(Protocol):
    provider_id: str

    def fetch(self, request: ProviderRequest) -> ProviderResult: ...


def no_data(
    *,
    provider: str,
    reason: Literal[
        "authentication_required",
        "rate_limited",
        "not_found",
        "stale_data",
        "unsupported",
        "provider_error",
    ],
    message: str,
    as_of: datetime,
    retryable: bool,
) -> NoData:
    return NoData(
        provider=provider,
        reason=reason,
        message=message,
        as_of=as_of,
        retryable=retryable,
    )


class ProviderRouter:
    def __init__(
        self,
        *,
        providers: Mapping[str, EvidenceProvider],
        fallback_chains: Mapping[str, tuple[str, ...]] | None = None,
    ) -> None:
        self._providers = dict(providers)
        self._fallback_chains = dict(fallback_chains or {})

    def fetch(
        self,
        provider_id: str,
        request: ProviderRequest,
        *,
        allow_fallback: bool = False,
    ) -> ProviderResult:
        if provider_id not in self._providers:
            raise KeyError(f"unknown provider: {provider_id}")
        result = self._providers[provider_id].fetch(request)
        if result.status == "success" or not allow_fallback:
            return result
        for fallback_id in self._fallback_chains.get(provider_id, ()):
            if fallback_id not in self._providers:
                raise KeyError(f"unknown fallback provider: {fallback_id}")
            fallback_result = self._providers[fallback_id].fetch(request)
            if fallback_result.status == "success":
                return fallback_result
        return result

