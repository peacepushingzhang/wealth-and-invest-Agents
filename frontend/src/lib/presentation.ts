import type { EvidenceItem, Market } from "@/lib/api";
import type { EvidenceView } from "@/data/demo";

export const gradeLabels = {
  maintain: "维持",
  watch: "观察",
  research: "研究",
  rebalance_candidate: "再平衡候选",
} as const;

export const marketLabels: Record<Market, string> = {
  CN: "A股",
  US: "美股",
  ETF: "ETF",
  GLOBAL: "全球",
};

export const actionLabels = {
  accepted: "接受",
  modified: "调整后接受",
  rejected: "拒绝",
  deferred: "暂缓",
} as const;

export function formatCurrency(value: number, currency = "CNY"): string {
  return new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(value));
}

export function evidenceToView(item: EvidenceItem, index: number): EvidenceView {
  const tierLabels = {
    S1: "正式披露",
    S2: "管理层原声",
    S3: "结构化市场数据",
    S4: "新闻线索",
    S5: "社区情绪",
  } as const;
  return {
    id: String(index + 1).padStart(2, "0"),
    title: item.title,
    source: item.source_name,
    tier: item.source_tier,
    tierLabel: tierLabels[item.source_tier],
    publishedAt: formatDateTime(item.published_at),
    availableAsOf: formatDateTime(item.available_as_of),
    claimType: item.claim_type,
    excerpt: item.content_excerpt ?? "该证据未保存可展示的摘录，请查看原始来源。",
    url: item.url,
  };
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "请求失败，请检查后端服务。";
}
