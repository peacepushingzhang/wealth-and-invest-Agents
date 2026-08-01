from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from wealthpilot.domain.models import EvidenceItem


@dataclass(frozen=True)
class ExternalResearchResult:
    summaries: dict[str, str]


class ExternalResearchRuntime(Protocol):
    def execute(
        self,
        context: object,
        evidence: list[EvidenceItem],
    ) -> ExternalResearchResult: ...
