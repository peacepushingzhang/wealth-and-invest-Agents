from __future__ import annotations

from collections.abc import Iterable
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ConfigDict, Field, model_validator

from wealthpilot.agents.registry import get_agent
from wealthpilot.domain.evidence import filter_eligible_evidence
from wealthpilot.domain.models import (
    AgentFinding,
    EvidenceItem,
    FindingStatus,
    Market,
    PortfolioRecommendation,
    RecommendationGrade,
    RunKind,
    RunRecord,
    RunStatus,
    SourceTier,
)
from wealthpilot.runtime import ExternalResearchResult as _ExternalResearchResult
from wealthpilot.runtime import ExternalResearchRuntime

ExternalResearchResult = _ExternalResearchResult


class WorkflowContext(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: RunKind
    analysis_as_of: object
    target: str | None = None
    market: Market | None = None
    portfolio_markets: tuple[Market, ...] = ()
    evidence: list[EvidenceItem] = Field(default_factory=list)
    include_sentiment: bool = False
    historical: bool = False
    has_new_earnings: bool = False
    abnormal_market: bool = False
    fail_agents: tuple[str, ...] = ()

    @model_validator(mode="after")
    def validate_context(self) -> WorkflowContext:
        from datetime import datetime

        if not isinstance(self.analysis_as_of, datetime):
            raise ValueError("analysis_as_of must be a datetime")
        if self.analysis_as_of.tzinfo is None or self.analysis_as_of.utcoffset() is None:
            raise ValueError("analysis_as_of must be timezone-aware")
        if self.kind is RunKind.SECURITY and (not self.target or self.market is None):
            raise ValueError("security research requires target and market")
        return self


class WorkflowResult(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    run: RunRecord
    findings: list[AgentFinding]
    recommendation: PortfolioRecommendation | None = None


class WorkflowState(TypedDict):
    context: WorkflowContext
    activated_agent_ids: list[str]
    findings: list[AgentFinding]
    errors: list[str]
    runtime_summaries: dict[str, str]
    recommendation: PortfolioRecommendation | None
    run: RunRecord | None


class WorkflowEngine:
    def __init__(self, external_runtime: ExternalResearchRuntime | None = None) -> None:
        self._external_runtime = external_runtime
        graph = StateGraph(WorkflowState)
        graph.add_node("plan", self._plan)
        graph.add_node("research", self._research)
        graph.add_node("debate", self._debate)
        graph.add_node("risk", self._risk)
        graph.add_node("governance", self._governance)
        graph.add_node("finalize", self._finalize)
        graph.add_edge(START, "plan")
        graph.add_edge("plan", "research")
        graph.add_edge("research", "debate")
        graph.add_edge("debate", "risk")
        graph.add_edge("risk", "governance")
        graph.add_edge("governance", "finalize")
        graph.add_edge("finalize", END)
        self.compiled_graph = graph.compile()

    def run(self, context: WorkflowContext) -> WorkflowResult:
        runtime_summaries: dict[str, str] = {}
        runtime_errors: list[str] = []
        eligible = filter_eligible_evidence(context.evidence, context.analysis_as_of)
        if (
            self._external_runtime is not None
            and context.kind is RunKind.SECURITY
            and eligible
        ):
            try:
                runtime_summaries = self._external_runtime.execute(
                    context,
                    eligible,
                ).summaries
            except Exception as exc:
                runtime_errors.append(f"external_runtime failed: {exc}")
        state: WorkflowState = {
            "context": context,
            "activated_agent_ids": [],
            "findings": [],
            "errors": runtime_errors,
            "runtime_summaries": runtime_summaries,
            "recommendation": None,
            "run": None,
        }
        final = self.compiled_graph.invoke(state)
        return WorkflowResult(
            run=final["run"],
            findings=final["findings"],
            recommendation=final["recommendation"],
        )

    @staticmethod
    def _market_agents(markets: Iterable[Market]) -> list[str]:
        selected: list[str] = []
        market_set = set(markets)
        if Market.CN in market_set:
            selected.append("cn_equity_analyst")
        if Market.US in market_set:
            selected.append("us_equity_analyst")
        return selected

    def _select_agents(self, context: WorkflowContext) -> list[str]:
        if context.kind is RunKind.DAILY:
            return ["management_voice", "news_macro"]
        if context.kind is RunKind.WEEKLY:
            agents = [
                "wealth_planner",
                "investment_strategist",
                *self._market_agents(context.portfolio_markets),
                "fundamentals_valuation",
            ]
            if context.has_new_earnings:
                agents.append("earnings_interpreter")
            agents.append("news_macro")
            if context.abnormal_market:
                agents.append("market_technical")
            agents.extend(
                ["risk_aggressive", "risk_conservative", "risk_neutral", "cio"]
            )
            return agents

        agents = [
            *self._market_agents((context.market,) if context.market else ()),
            "fundamentals_valuation",
            "earnings_interpreter",
            "management_voice",
            "news_macro",
            "market_technical",
        ]
        if context.include_sentiment and not context.historical:
            agents.append("sentiment")
        agents.extend(
            [
                "bull_researcher",
                "bear_researcher",
                "research_judge",
                "risk_aggressive",
                "risk_conservative",
                "risk_neutral",
                "cio",
            ]
        )
        return agents

    def _plan(self, state: WorkflowState) -> dict[str, object]:
        return {"activated_agent_ids": self._select_agents(state["context"])}

    def _execute_agents(
        self,
        state: WorkflowState,
        *,
        categories: tuple[str, ...],
    ) -> tuple[list[AgentFinding], list[str]]:
        context = state["context"]
        eligible = filter_eligible_evidence(context.evidence, context.analysis_as_of)
        findings: list[AgentFinding] = []
        errors: list[str] = []
        for agent_id in state["activated_agent_ids"]:
            agent = get_agent(agent_id)
            if agent.category not in categories:
                continue
            if agent_id in context.fail_agents:
                errors.append(f"{agent_id} failed")
                findings.append(
                    AgentFinding(
                        agent_id=agent_id,
                        status=FindingStatus.FAILED,
                        summary=f"{agent.display_name}执行失败，已保留其他 Agent 结果。",
                        confidence=0,
                        data_gaps=["agent execution failed"],
                        analysis_as_of=context.analysis_as_of,
                    )
                )
                continue
            accessible = [
                item
                for item in eligible
                if (
                    not agent.evidence_tiers
                    or item.source_tier.value in agent.evidence_tiers
                )
                and (not agent.markets or item.market.value in agent.markets)
            ]
            runtime_summary = state["runtime_summaries"].get(agent_id)
            requires_evidence = agent.category in ("research", "debate")
            if requires_evidence and not accessible:
                status = FindingStatus.NO_DATA
                summary = f"{agent.display_name}在截止时间前没有可用证据。"
                confidence = 0.2
                data_gaps = ["no eligible evidence"]
            elif runtime_summary:
                status = FindingStatus.COMPLETE
                summary = runtime_summary
                confidence = min(0.9, 0.68 + len(accessible) * 0.04)
                data_gaps = []
            else:
                status = FindingStatus.COMPLETE
                summary = (
                    f"{agent.display_name}完成分析，使用 {len(accessible)} 条合格证据。"
                    if accessible
                    else f"{agent.display_name}完成组合约束分析。"
                )
                confidence = min(0.9, 0.55 + len(accessible) * 0.08)
                data_gaps = []
            findings.append(
                AgentFinding(
                    agent_id=agent_id,
                    status=status,
                    summary=summary,
                    confidence=confidence,
                    evidence_ids=[item.evidence_id for item in accessible],
                    data_gaps=data_gaps,
                    analysis_as_of=context.analysis_as_of,
                )
            )
        return findings, errors

    def _run_stage(
        self,
        state: WorkflowState,
        categories: tuple[str, ...],
    ) -> dict[str, object]:
        new_findings, new_errors = self._execute_agents(state, categories=categories)
        return {
            "findings": [*state["findings"], *new_findings],
            "errors": [*state["errors"], *new_errors],
        }

    def _research(self, state: WorkflowState) -> dict[str, object]:
        return self._run_stage(state, ("personal", "research"))

    def _debate(self, state: WorkflowState) -> dict[str, object]:
        return self._run_stage(state, ("debate",))

    def _risk(self, state: WorkflowState) -> dict[str, object]:
        return self._run_stage(state, ("risk",))

    def _governance(self, state: WorkflowState) -> dict[str, object]:
        result = self._run_stage(state, ("governance",))
        context = state["context"]
        if "cio" not in state["activated_agent_ids"]:
            return {**result, "recommendation": None}
        all_findings = result["findings"]
        assert isinstance(all_findings, list)
        evidence_ids = list(
            dict.fromkeys(
                evidence_id
                for finding in all_findings
                for evidence_id in finding.evidence_ids
            )
        )
        has_s1 = any(
            item.evidence_id in evidence_ids and item.source_tier is SourceTier.S1
            for item in context.evidence
        )
        has_failure = any(
            finding.status is FindingStatus.FAILED for finding in all_findings
        )
        grade = (
            RecommendationGrade.WATCH
            if has_s1 and not has_failure
            else RecommendationGrade.RESEARCH
        )
        scope = "portfolio" if context.kind is RunKind.WEEKLY else "security"
        target = "portfolio" if scope == "portfolio" else str(context.target)
        recommendation = PortfolioRecommendation(
            scope=scope,
            target=target,
            grade=grade,
            confidence=0.72 if has_s1 and not has_failure else 0.48,
            thesis="证据与组合约束已汇总，当前结论需要按复查条件持续验证。",
            supporting_evidence_ids=evidence_ids,
            contradicting_evidence_ids=[],
            portfolio_impact="关注配置偏离、集中度与关键基本面变化。",
            risk_flags=[
                risk_flag
                for finding in all_findings
                for risk_flag in finding.risk_flags
            ],
            next_actions=["核对证据缺口并记录人工决策"],
            review_triggers=["新财报、正式公告或组合偏离越过再平衡带宽"],
            analysis_as_of=context.analysis_as_of,
        )
        return {**result, "recommendation": recommendation}

    def _finalize(self, state: WorkflowState) -> dict[str, object]:
        degraded = bool(state["errors"]) or any(
            finding.status in (FindingStatus.FAILED, FindingStatus.NO_DATA)
            for finding in state["findings"]
        )
        status = RunStatus.DEGRADED if degraded else RunStatus.COMPLETED
        run = RunRecord(
            kind=state["context"].kind,
            status=status,
            target=state["context"].target,
            analysis_as_of=state["context"].analysis_as_of,
            activated_agent_ids=state["activated_agent_ids"],
            finding_ids=[finding.finding_id for finding in state["findings"]],
            recommendation_id=(
                state["recommendation"].recommendation_id
                if state["recommendation"]
                else None
            ),
            error_messages=state["errors"],
        )
        return {"run": run}
