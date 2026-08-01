from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel
from sqlalchemy import JSON, DateTime, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from wealthpilot.domain.models import (
    DecisionLog,
    EvidenceItem,
    InvestmentPolicyStatement,
    PortfolioRecommendation,
    PortfolioSnapshot,
)
from wealthpilot.graphs.workflows import WorkflowResult


class Base(DeclarativeBase):
    pass


class JsonRecord(Base):
    __tablename__ = "records"

    record_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    record_type: Mapped[str] = mapped_column(String(40), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)


ModelT = TypeVar("ModelT", bound=BaseModel)


class WealthPilotStore:
    def __init__(self, database_path: Path, *, mode: str) -> None:
        self.database_path = database_path.resolve()
        self.mode = mode
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._engine = create_engine(f"sqlite:///{self.database_path}", future=True)
        Base.metadata.create_all(self._engine)

    def _save(self, record_type: str, record_id: str, model: BaseModel) -> None:
        record = JsonRecord(
            record_id=record_id,
            record_type=record_type,
            created_at=datetime.now(UTC),
            payload=model.model_dump(mode="json", exclude_computed_fields=True),
        )
        with Session(self._engine) as session:
            session.merge(record)
            session.commit()

    def _get(self, record_id: str, model: type[ModelT]) -> ModelT | None:
        with Session(self._engine) as session:
            record = session.get(JsonRecord, record_id)
            return model.model_validate(record.payload) if record else None

    def _latest(self, record_type: str, model: type[ModelT]) -> ModelT | None:
        statement = (
            select(JsonRecord)
            .where(JsonRecord.record_type == record_type)
            .order_by(JsonRecord.created_at.desc())
            .limit(1)
        )
        with Session(self._engine) as session:
            record = session.scalar(statement)
            return model.model_validate(record.payload) if record else None

    def _list(
        self,
        record_type: str,
        model: type[ModelT],
        *,
        newest_first: bool = False,
        limit: int | None = None,
    ) -> list[ModelT]:
        ordering = JsonRecord.created_at.desc() if newest_first else JsonRecord.created_at.asc()
        statement = (
            select(JsonRecord)
            .where(JsonRecord.record_type == record_type)
            .order_by(ordering)
        )
        if limit is not None:
            statement = statement.limit(limit)
        with Session(self._engine) as session:
            return [model.model_validate(record.payload) for record in session.scalars(statement)]

    def save_ips(self, ips: InvestmentPolicyStatement) -> None:
        self._save("ips", ips.ips_id, ips)

    def get_latest_ips(self) -> InvestmentPolicyStatement | None:
        return self._latest("ips", InvestmentPolicyStatement)

    def save_portfolio(self, snapshot: PortfolioSnapshot) -> None:
        self._save("portfolio", snapshot.snapshot_id, snapshot)

    def get_latest_portfolio(self) -> PortfolioSnapshot | None:
        return self._latest("portfolio", PortfolioSnapshot)

    def save_evidence(self, evidence: EvidenceItem) -> EvidenceItem:
        statement = select(JsonRecord).where(
            JsonRecord.record_type == "evidence",
            JsonRecord.payload["content_hash"].as_string() == evidence.content_hash,
        )
        with Session(self._engine) as session:
            existing = session.scalar(statement)
            if existing:
                return EvidenceItem.model_validate(existing.payload)
        self._save("evidence", evidence.evidence_id, evidence)
        return evidence

    def get_evidence(self, evidence_id: str) -> EvidenceItem | None:
        return self._get(evidence_id, EvidenceItem)

    def list_evidence(self, *, limit: int | None = None) -> list[EvidenceItem]:
        return self._list("evidence", EvidenceItem, newest_first=True, limit=limit)

    def save_workflow_result(self, result: WorkflowResult) -> None:
        self._save("run", result.run.run_id, result)
        if result.recommendation:
            self._save(
                "recommendation",
                result.recommendation.recommendation_id,
                result.recommendation,
            )

    def get_workflow_result(self, run_id: str) -> WorkflowResult | None:
        return self._get(run_id, WorkflowResult)

    def list_workflow_results(
        self,
        *,
        kind: str | None = None,
        limit: int = 20,
    ) -> list[WorkflowResult]:
        results = self._list("run", WorkflowResult, newest_first=True)
        if kind is not None:
            results = [result for result in results if result.run.kind.value == kind]
        return results[:limit]

    def get_recommendation(self, recommendation_id: str) -> PortfolioRecommendation | None:
        return self._get(recommendation_id, PortfolioRecommendation)

    def save_decision(self, decision: DecisionLog) -> None:
        self._save("decision", decision.decision_id, decision)

    def get_decision(self, decision_id: str) -> DecisionLog | None:
        return self._get(decision_id, DecisionLog)

    def list_decisions(self, *, limit: int = 20) -> list[DecisionLog]:
        return self._list("decision", DecisionLog, newest_first=True, limit=limit)


class StoreFactory:
    def __init__(self, base_directory: Path | str) -> None:
        self._base_directory = Path(base_directory).expanduser().resolve()

    def for_mode(self, mode: str) -> WealthPilotStore:
        if mode not in {"live", "demo"}:
            raise ValueError("mode must be 'live' or 'demo'")
        return WealthPilotStore(
            self._base_directory / mode / "wealthpilot.sqlite3",
            mode=mode,
        )
