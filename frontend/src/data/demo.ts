export type EvidenceView = {
  id: string;
  title: string;
  source: string;
  tier: "S1" | "S2" | "S3" | "S4" | "S5";
  tierLabel: string;
  publishedAt: string;
  availableAsOf: string;
  claimType: string;
  excerpt: string;
  url: string;
};

export const demoEvidence: EvidenceView[] = [
  {
    id: "01",
    title: "Apple FY2026 Q3 Form 10-Q",
    source: "SEC EDGAR",
    tier: "S1",
    tierLabel: "正式披露",
    publishedAt: "2026-07-25 08:00 UTC",
    availableAsOf: "2026-07-25 08:00 UTC",
    claimType: "verified_fact",
    excerpt: "服务业务维持增长，但硬件毛利率与营运资金变化仍需结合下一期披露复核。",
    url: "https://www.sec.gov/edgar/search/",
  },
  {
    id: "02",
    title: "制造业采购经理指数月度数据",
    source: "国家统计局",
    tier: "S1",
    tierLabel: "宏观原始数据",
    publishedAt: "2026-07-27 01:30 UTC",
    availableAsOf: "2026-07-27 01:30 UTC",
    claimType: "verified_fact",
    excerpt: "本条仅用于组合宏观暴露判断，不直接推出证券交易结论。",
    url: "https://www.stats.gov.cn/",
  },
  {
    id: "03",
    title: "管理层业绩会答问摘要",
    source: "公司 IR",
    tier: "S2",
    tierLabel: "管理层原声",
    publishedAt: "2026-07-25 10:00 UTC",
    availableAsOf: "2026-07-25 10:00 UTC",
    claimType: "management_claim",
    excerpt: "管理层对下半年需求保持审慎乐观；该陈述不覆盖正式公告中的量化事实。",
    url: "https://investor.apple.com/",
  },
];

export const holdings = [
  {
    ticker: "510300",
    name: "沪深300 ETF",
    market: "A股",
    value: "¥328,400",
    weight: "38.2%",
    change: "+1.8%",
    status: "维持",
  },
  {
    ticker: "AAPL",
    name: "Apple",
    market: "美股",
    value: "¥180,600",
    weight: "21.0%",
    change: "-0.6%",
    status: "观察",
  },
  {
    ticker: "511010",
    name: "国债 ETF",
    market: "A股",
    value: "¥142,800",
    weight: "16.6%",
    change: "+0.2%",
    status: "维持",
  },
  {
    ticker: "CASH",
    name: "现金及货币基金",
    market: "组合",
    value: "¥208,200",
    weight: "24.2%",
    change: "—",
    status: "维持",
  },
];

export const intelligenceItems = [
  {
    time: "07:21",
    scope: "持仓",
    title: "AAPL 新增一份正式披露",
    detail: "已通过 SEC EDGAR 收录，等待财报与估值 Agents 联合解释。",
    tier: "S1",
  },
  {
    time: "06:48",
    scope: "宏观",
    title: "人民币流动性环境未触发配置阈值",
    detail: "人民银行与统计局数据方向一致，暂不改变再平衡候选。",
    tier: "S1",
  },
  {
    time: "06:13",
    scope: "管理层",
    title: "互动平台出现需求表述变化",
    detail: "已标记 management_claim，须等待正式公告验证。",
    tier: "S2",
  },
];
