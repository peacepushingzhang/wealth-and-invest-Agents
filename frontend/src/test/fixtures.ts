import type {
  DecisionLog,
  EvidenceItem,
  PortfolioSnapshot,
  WorkflowResult,
} from "@/lib/api";

export const portfolioFixture: PortfolioSnapshot = {
  snapshot_id: "portfolio-1",
  as_of: "2026-07-28T12:00:00+00:00",
  base_currency: "CNY",
  holdings: [
    {
      ticker: "AAPL",
      name: "Apple",
      market: "US",
      asset_type: "equity",
      quantity: 10,
      market_value: 2200,
      currency: "USD",
      cost_basis: 1800,
    },
  ],
  cash: 800,
  total_value: 3000,
};

export const evidenceFixture: EvidenceItem = {
  evidence_id: "evidence-1",
  market: "US",
  ticker_or_scope: "AAPL",
  source_tier: "S1",
  source_name: "SEC EDGAR",
  source_kind: "filing",
  title: "Apple 10-Q",
  url: "https://www.sec.gov/example",
  speaker: null,
  published_at: "2026-07-25T08:00:00+00:00",
  available_as_of: "2026-07-25T08:00:00+00:00",
  retrieved_at: "2026-07-28T08:00:00+00:00",
  claim_type: "verified_fact",
  content_excerpt: "正式披露显示现金流保持稳定。",
};

export const weeklyRunFixture: WorkflowResult = {
  run: {
    run_id: "run-weekly-1",
    kind: "weekly_review",
    status: "completed",
    target: null,
    analysis_as_of: "2026-07-28T12:00:00+00:00",
    activated_agent_ids: ["wealth_planner", "cio"],
    finding_ids: ["finding-1"],
    recommendation_id: "recommendation-1",
    error_messages: [],
  },
  findings: [
    {
      finding_id: "finding-1",
      agent_id: "wealth_planner",
      status: "complete",
      summary: "备用金与投资期限约束已核验。",
      confidence: 0.8,
      evidence_ids: ["evidence-1"],
      opposing_evidence_ids: [],
      risk_flags: [],
      data_gaps: [],
      analysis_as_of: "2026-07-28T12:00:00+00:00",
    },
  ],
  recommendation: {
    recommendation_id: "recommendation-1",
    scope: "portfolio",
    target: "portfolio",
    grade: "watch",
    confidence: 0.74,
    thesis: "组合风险仍在 IPS 边界内。",
    supporting_evidence_ids: ["evidence-1"],
    contradicting_evidence_ids: [],
    portfolio_impact: "继续监测集中度。",
    risk_flags: [],
    next_actions: ["补充月末组合快照"],
    review_triggers: ["新财报或配置偏离越过带宽"],
    analysis_as_of: "2026-07-28T12:00:00+00:00",
  },
};

export const securityRunFixture: WorkflowResult = {
  ...weeklyRunFixture,
  run: {
    ...weeklyRunFixture.run,
    run_id: "run-security-1",
    kind: "security_research",
    target: "AAPL",
  },
  findings: [
    {
      ...weeklyRunFixture.findings[0],
      finding_id: "bull-1",
      agent_id: "bull_researcher",
      summary: "服务收入提高现金流可见性。",
    },
    {
      ...weeklyRunFixture.findings[0],
      finding_id: "bear-1",
      agent_id: "bear_researcher",
      summary: "估值缓冲仍然有限。",
    },
  ],
  recommendation: {
    ...weeklyRunFixture.recommendation!,
    scope: "security",
    target: "AAPL",
    thesis: "增长质量尚可，但需要等待下一份正式披露。",
  },
};

export const decisionFixture: DecisionLog = {
  decision_id: "decision-1",
  recommendation_id: "recommendation-1",
  recorded_at: "2026-07-28T12:05:00+00:00",
  user_action: "deferred",
  rationale: "等待下一次正式披露后复核。",
  actual_action: null,
};
