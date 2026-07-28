from __future__ import annotations

import csv
import io
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, ConfigDict

from wealthpilot.agents.registry import list_agents
from wealthpilot.domain.models import (
    DecisionLog,
    InvestmentPolicyStatement,
    Market,
    PortfolioSnapshot,
    ReviewOutcome,
    RunKind,
)
from wealthpilot.graphs.workflows import WorkflowContext, WorkflowEngine, WorkflowResult
from wealthpilot.providers.manual import ManualDocument, ManualDocumentProvider
from wealthpilot.storage import StoreFactory, WealthPilotStore


class ManualEvidenceRequest(ManualDocument):
    retrieved_at: datetime


class DailyRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_as_of: datetime


class WeeklyRunRequest(DailyRunRequest):
    has_new_earnings: bool = False
    abnormal_market: bool = False


class SecurityRunRequest(DailyRunRequest):
    target: str
    market: Market
    include_sentiment: bool = False
    historical: bool = False


def create_app(
    *,
    store: WealthPilotStore | None = None,
    mode: Literal["live", "demo"] | None = None,
) -> FastAPI:
    selected_mode = mode or os.getenv("WEALTHPILOT_MODE", "demo")
    if selected_mode not in {"live", "demo"}:
        raise ValueError("WEALTHPILOT_MODE must be live or demo")
    active_store = store or StoreFactory(
        Path(os.getenv("WEALTHPILOT_DATA_DIR", "data"))
    ).for_mode(selected_mode)
    engine = WorkflowEngine()
    manual_provider = ManualDocumentProvider()
    app = FastAPI(title="WealthPilot API", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": selected_mode}

    @app.post(
        "/profiles/ips",
        response_model=InvestmentPolicyStatement,
        status_code=status.HTTP_201_CREATED,
    )
    def save_ips(ips: InvestmentPolicyStatement) -> InvestmentPolicyStatement:
        active_store.save_ips(ips)
        return ips

    @app.get("/profiles/ips", response_model=InvestmentPolicyStatement)
    def get_ips() -> InvestmentPolicyStatement:
        ips = active_store.get_latest_ips()
        if not ips:
            raise HTTPException(status_code=404, detail="IPS not found")
        return ips

    @app.post(
        "/portfolio/import",
        response_model=PortfolioSnapshot,
        status_code=status.HTTP_201_CREATED,
    )
    def save_portfolio(snapshot: PortfolioSnapshot) -> PortfolioSnapshot:
        active_store.save_portfolio(snapshot)
        return snapshot

    @app.post(
        "/portfolio/import/csv",
        response_model=PortfolioSnapshot,
        status_code=status.HTTP_201_CREATED,
    )
    async def import_portfolio_csv(
        file: Annotated[UploadFile, File()],
        as_of: Annotated[datetime, Query()],
        cash: Annotated[float, Query(ge=0)] = 0,
        base_currency: Annotated[
            str, Query(min_length=3, max_length=3)
        ] = "CNY",
    ) -> PortfolioSnapshot:
        content = (await file.read()).decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(content)))
        if not rows:
            raise HTTPException(status_code=422, detail="CSV contains no holdings")
        holdings = []
        for row in rows:
            holding = {
                "ticker": row["ticker"],
                "name": row["name"],
                "market": row["market"],
                "asset_type": row["asset_type"],
                "quantity": float(row["quantity"]),
                "market_value": float(row["market_value"]),
                "currency": row["currency"],
            }
            if row.get("cost_basis"):
                holding["cost_basis"] = float(row["cost_basis"])
            holdings.append(holding)
        snapshot = PortfolioSnapshot(
            as_of=as_of,
            base_currency=base_currency,
            holdings=holdings,
            cash=cash,
        )
        active_store.save_portfolio(snapshot)
        return snapshot

    @app.get("/portfolio/current", response_model=PortfolioSnapshot)
    def current_portfolio() -> PortfolioSnapshot:
        snapshot = active_store.get_latest_portfolio()
        if not snapshot:
            raise HTTPException(status_code=404, detail="Portfolio not found")
        return snapshot

    @app.get("/agents")
    def agents() -> list[dict[str, object]]:
        return [agent.as_dict() for agent in list_agents()]

    @app.post("/evidence/manual", status_code=status.HTTP_201_CREATED)
    def ingest_manual_evidence(payload: ManualEvidenceRequest):
        document = ManualDocument.model_validate(
            payload.model_dump(exclude={"retrieved_at"})
        )
        result = manual_provider.ingest(document, retrieved_at=payload.retrieved_at)
        for evidence in result.evidence:
            active_store.save_evidence(evidence)
        return result.evidence[0]

    @app.get("/evidence/{evidence_id}")
    def evidence(evidence_id: str):
        item = active_store.get_evidence(evidence_id)
        if not item:
            raise HTTPException(status_code=404, detail="Evidence not found")
        return item

    def execute(context: WorkflowContext) -> WorkflowResult:
        result = engine.run(context)
        active_store.save_workflow_result(result)
        return result

    @app.post(
        "/runs/daily-intelligence",
        response_model=WorkflowResult,
        status_code=status.HTTP_201_CREATED,
    )
    def daily_run(payload: DailyRunRequest) -> WorkflowResult:
        portfolio = active_store.get_latest_portfolio()
        markets = tuple({holding.market for holding in portfolio.holdings}) if portfolio else ()
        return execute(
            WorkflowContext(
                kind=RunKind.DAILY,
                analysis_as_of=payload.analysis_as_of,
                portfolio_markets=markets,
                evidence=active_store.list_evidence(),
            )
        )

    @app.post(
        "/runs/weekly-review",
        response_model=WorkflowResult,
        status_code=status.HTTP_201_CREATED,
    )
    def weekly_run(payload: WeeklyRunRequest) -> WorkflowResult:
        portfolio = active_store.get_latest_portfolio()
        markets = tuple({holding.market for holding in portfolio.holdings}) if portfolio else ()
        return execute(
            WorkflowContext(
                kind=RunKind.WEEKLY,
                analysis_as_of=payload.analysis_as_of,
                portfolio_markets=markets,
                evidence=active_store.list_evidence(),
                has_new_earnings=payload.has_new_earnings,
                abnormal_market=payload.abnormal_market,
            )
        )

    @app.post(
        "/runs/security-research",
        response_model=WorkflowResult,
        status_code=status.HTTP_201_CREATED,
    )
    def security_run(payload: SecurityRunRequest) -> WorkflowResult:
        return execute(
            WorkflowContext(
                kind=RunKind.SECURITY,
                target=payload.target,
                market=payload.market,
                analysis_as_of=payload.analysis_as_of,
                evidence=active_store.list_evidence(),
                include_sentiment=payload.include_sentiment,
                historical=payload.historical,
            )
        )

    @app.get("/runs/{run_id}", response_model=WorkflowResult)
    def get_run(run_id: str) -> WorkflowResult:
        result = active_store.get_workflow_result(run_id)
        if not result:
            raise HTTPException(status_code=404, detail="Run not found")
        return result

    @app.post(
        "/decisions",
        response_model=DecisionLog,
        status_code=status.HTTP_201_CREATED,
    )
    def save_decision(decision: DecisionLog) -> DecisionLog:
        if not active_store.get_recommendation(decision.recommendation_id):
            raise HTTPException(status_code=404, detail="Recommendation not found")
        active_store.save_decision(decision)
        return decision

    @app.get("/reviews/{decision_id}", response_model=ReviewOutcome)
    def review(decision_id: str) -> ReviewOutcome:
        decision = active_store.get_decision(decision_id)
        if not decision:
            raise HTTPException(status_code=404, detail="Decision not found")
        return ReviewOutcome(
            decision_id=decision.decision_id,
            status="pending_outcome",
            summary="等待后续观察窗口与正式数据后再进行结果复盘。",
            observed_at=datetime.now(UTC),
        )

    return app


app = create_app()
