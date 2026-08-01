from __future__ import annotations

import csv
import io
import os
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict

from wealthpilot.agents.registry import list_agents
from wealthpilot.domain.models import (
    DecisionLog,
    EvidenceItem,
    InvestmentPolicyStatement,
    Market,
    PortfolioRecommendation,
    PortfolioSnapshot,
    ReviewOutcome,
    RunKind,
)
from wealthpilot.graphs.workflows import WorkflowContext, WorkflowEngine, WorkflowResult
from wealthpilot.integrations import build_external_runtime, integration_status
from wealthpilot.providers.base import (
    EvidenceProvider,
    ProviderRequest,
    ProviderResult,
    ProviderSuccess,
)
from wealthpilot.providers.fred import FredProvider
from wealthpilot.providers.manual import ManualDocument, ManualDocumentProvider
from wealthpilot.providers.sec import SecEdgarProvider
from wealthpilot.providers.tushare_provider import TushareProvider
from wealthpilot.providers.yfinance_provider import YFinanceProvider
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
    providers: Mapping[str, EvidenceProvider] | None = None,
) -> FastAPI:
    selected_mode = mode or os.getenv("WEALTHPILOT_MODE", "demo")
    if selected_mode not in {"live", "demo"}:
        raise ValueError("WEALTHPILOT_MODE must be live or demo")
    data_dir = Path(os.getenv("WEALTHPILOT_DATA_DIR", "data"))
    active_store = store or StoreFactory(data_dir).for_mode(selected_mode)
    engine = WorkflowEngine(external_runtime=build_external_runtime(data_dir))
    manual_provider = ManualDocumentProvider()
    provider_registry = (
        dict(providers)
        if providers is not None
        else {
            "sec_edgar": SecEdgarProvider(user_agent=os.getenv("SEC_USER_AGENT", "")),
            "fred": FredProvider(api_key=os.getenv("FRED_API_KEY", "")),
            "tushare": TushareProvider(token=os.getenv("TUSHARE_TOKEN", "")),
            "yfinance": YFinanceProvider(),
        }
    )
    app = FastAPI(title="WealthPilot API", version="0.1.0")
    allowed_origins = [
        origin.strip()
        for origin in os.getenv(
            "WEALTHPILOT_CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,"
            "http://localhost:3100,http://127.0.0.1:3100",
        ).split(",")
        if origin.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": selected_mode}

    @app.get("/integrations/status")
    def integrations():
        return integration_status(data_dir)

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

    @app.post(
        "/providers/{provider_id}/fetch",
        response_model=ProviderResult,
        status_code=status.HTTP_201_CREATED,
    )
    def fetch_provider(provider_id: str, payload: ProviderRequest) -> ProviderResult:
        if selected_mode == "demo":
            raise HTTPException(
                status_code=403,
                detail="External providers are disabled in demo mode",
            )
        provider = provider_registry.get(provider_id)
        if provider is None:
            raise HTTPException(status_code=404, detail="Provider not found")
        result = provider.fetch(payload)
        if isinstance(result, ProviderSuccess):
            saved = [active_store.save_evidence(item) for item in result.evidence]
            return ProviderSuccess(provider=result.provider, evidence=saved)
        return result

    @app.post("/evidence/manual", status_code=status.HTTP_201_CREATED)
    def ingest_manual_evidence(payload: ManualEvidenceRequest):
        document = ManualDocument.model_validate(
            payload.model_dump(exclude={"retrieved_at"})
        )
        result = manual_provider.ingest(document, retrieved_at=payload.retrieved_at)
        return active_store.save_evidence(result.evidence[0])

    @app.get("/evidence", response_model=list[EvidenceItem])
    def list_evidence(limit: Annotated[int, Query(ge=1, le=200)] = 50):
        return active_store.list_evidence(limit=limit)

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

    @app.get("/runs", response_model=list[WorkflowResult])
    def list_runs(
        kind: Annotated[RunKind | None, Query()] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> list[WorkflowResult]:
        return active_store.list_workflow_results(
            kind=kind.value if kind else None,
            limit=limit,
        )

    @app.get(
        "/recommendations/{recommendation_id}",
        response_model=PortfolioRecommendation,
    )
    def get_recommendation(recommendation_id: str) -> PortfolioRecommendation:
        recommendation = active_store.get_recommendation(recommendation_id)
        if not recommendation:
            raise HTTPException(status_code=404, detail="Recommendation not found")
        return recommendation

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

    @app.get("/decisions", response_model=list[DecisionLog])
    def list_decisions(
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> list[DecisionLog]:
        return active_store.list_decisions(limit=limit)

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
