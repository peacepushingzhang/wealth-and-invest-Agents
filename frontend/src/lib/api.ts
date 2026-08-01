export type Market = "CN" | "US" | "ETF" | "GLOBAL";
export type RunKind =
  | "daily_intelligence"
  | "weekly_review"
  | "security_research";

export type Holding = {
  ticker: string;
  name: string;
  market: Market;
  asset_type: "equity" | "etf";
  quantity: number;
  market_value: number;
  currency: string;
  cost_basis: number | null;
};

export type PortfolioSnapshot = {
  snapshot_id: string;
  as_of: string;
  base_currency: string;
  holdings: Holding[];
  cash: number;
  total_value: number;
};

export type InvestmentPolicyStatement = {
  ips_id: string;
  base_currency: string;
  risk_score: number;
  investment_horizon_years: number;
  emergency_fund_months: number;
  target_allocations: Record<string, number>;
  rebalance_band: number;
  forbidden_assets: string[];
  created_at: string;
};

export type EvidenceItem = {
  evidence_id: string;
  market: Market;
  ticker_or_scope: string;
  source_tier: "S1" | "S2" | "S3" | "S4" | "S5";
  source_name: string;
  source_kind: string;
  title: string;
  url: string;
  speaker: string | null;
  published_at: string;
  available_as_of: string;
  retrieved_at: string;
  claim_type: string;
  content_excerpt: string | null;
};

export type AgentFinding = {
  finding_id: string;
  agent_id: string;
  status: "complete" | "degraded" | "no_data" | "failed";
  summary: string;
  confidence: number;
  evidence_ids: string[];
  opposing_evidence_ids: string[];
  risk_flags: string[];
  data_gaps: string[];
  analysis_as_of: string;
};

export type PortfolioRecommendation = {
  recommendation_id: string;
  scope: "security" | "portfolio";
  target: string;
  grade: "maintain" | "watch" | "research" | "rebalance_candidate";
  confidence: number;
  thesis: string;
  supporting_evidence_ids: string[];
  contradicting_evidence_ids: string[];
  portfolio_impact: string;
  risk_flags: string[];
  next_actions: string[];
  review_triggers: string[];
  analysis_as_of: string;
};

export type WorkflowResult = {
  run: {
    run_id: string;
    kind: RunKind;
    status: "pending" | "running" | "completed" | "degraded" | "failed";
    target: string | null;
    analysis_as_of: string;
    activated_agent_ids: string[];
    finding_ids: string[];
    recommendation_id: string | null;
    error_messages: string[];
  };
  findings: AgentFinding[];
  recommendation: PortfolioRecommendation | null;
};

export type DecisionLog = {
  decision_id: string;
  recommendation_id: string;
  recorded_at: string;
  user_action: "accepted" | "modified" | "rejected" | "deferred";
  rationale: string;
  actual_action: string | null;
};

export type AgentDefinition = {
  agent_id: string;
  display_name: string;
  category: string;
  input_contract: string;
  output_contract: string;
  activation_rule: string;
  evidence_tiers: string[];
  markets: string[];
  default_workflows: RunKind[];
  responsibility: string;
  non_goals: string[];
};

export type RuntimeStatus = {
  runtime_id: string;
  configured: boolean;
  available: boolean;
  ready: boolean;
  detail: string;
  version: string | null;
};

export type ProviderStatus = {
  provider_id: string;
  tier: string;
  configured: boolean;
  available: boolean;
  detail: string;
};

export type IntegrationStatus = {
  runtime: RuntimeStatus;
  providers: ProviderStatus[];
};

const apiBase = (
  process.env.NEXT_PUBLIC_WEALTHPILOT_API_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${apiBase}${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const detail = payload && typeof payload.detail === "string" ? payload.detail : null;
    throw new ApiError(detail ?? `API request failed with ${response.status}`, response.status);
  }
  return response.json() as Promise<T>;
}

export async function getCurrentPortfolio(): Promise<PortfolioSnapshot | null> {
  try {
    return await request<PortfolioSnapshot>("/portfolio/current");
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

export async function getInvestmentPolicy(): Promise<InvestmentPolicyStatement | null> {
  try {
    return await request<InvestmentPolicyStatement>("/profiles/ips");
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

export function listEvidence(limit = 50): Promise<EvidenceItem[]> {
  return request(`/evidence?limit=${limit}`);
}

export function listRuns(kind?: RunKind, limit = 20): Promise<WorkflowResult[]> {
  const query = new URLSearchParams();
  if (kind) query.set("kind", kind);
  query.set("limit", String(limit));
  return request(`/runs?${query.toString()}`);
}

export function listDecisions(limit = 20): Promise<DecisionLog[]> {
  return request(`/decisions?limit=${limit}`);
}

export function listAgents(): Promise<AgentDefinition[]> {
  return request("/agents");
}

export function getIntegrationStatus(): Promise<IntegrationStatus> {
  return request("/integrations/status");
}

export function runDailyIntelligence(analysisAsOf: string): Promise<WorkflowResult> {
  return request("/runs/daily-intelligence", {
    method: "POST",
    body: JSON.stringify({ analysis_as_of: analysisAsOf }),
  });
}

export function runWeeklyReview(
  analysisAsOf: string,
  options: { has_new_earnings?: boolean; abnormal_market?: boolean } = {},
): Promise<WorkflowResult> {
  return request("/runs/weekly-review", {
    method: "POST",
    body: JSON.stringify({ analysis_as_of: analysisAsOf, ...options }),
  });
}

export function runSecurityResearch(payload: {
  target: string;
  market: Market;
  analysis_as_of: string;
  include_sentiment: boolean;
  historical: boolean;
}): Promise<WorkflowResult> {
  return request("/runs/security-research", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function importPortfolioCsv(
  file: File,
  options: { asOf: string; cash: number; baseCurrency: string },
): Promise<PortfolioSnapshot> {
  const query = new URLSearchParams({
    as_of: options.asOf,
    cash: String(options.cash),
    base_currency: options.baseCurrency,
  });
  const body = new FormData();
  body.set("file", file);
  return request(`/portfolio/import/csv?${query.toString()}`, {
    method: "POST",
    body,
  });
}

export function saveDecision(
  payload: Omit<DecisionLog, "decision_id" | "actual_action"> & {
    actual_action?: string | null;
  },
): Promise<DecisionLog> {
  return request("/decisions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
