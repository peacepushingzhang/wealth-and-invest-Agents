"use client";

import { ArrowUpRight, ShieldAlert } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { EvidenceInspector } from "@/components/evidence-inspector";
import { PageHeader } from "@/components/page-header";
import { RunProgress } from "@/components/run-progress";
import {
  getCurrentPortfolio,
  listEvidence,
  listRuns,
  runWeeklyReview,
  type EvidenceItem,
  type PortfolioSnapshot,
  type WorkflowResult,
} from "@/lib/api";
import {
  errorMessage,
  evidenceToView,
  formatCurrency,
  formatDateTime,
  gradeLabels,
  marketLabels,
} from "@/lib/presentation";

export default function WeeklyOverview() {
  const [portfolio, setPortfolio] = useState<PortfolioSnapshot | null>(null);
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [latestRun, setLatestRun] = useState<WorkflowResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      getCurrentPortfolio(),
      listEvidence(),
      listRuns("weekly_review", 1),
    ])
      .then(([nextPortfolio, nextEvidence, runs]) => {
        if (!active) return;
        setPortfolio(nextPortfolio);
        setEvidence(nextEvidence);
        setLatestRun(runs[0] ?? null);
      })
      .catch((error) => active && setMessage(errorMessage(error)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const allocation = useMemo(() => {
    const total = portfolio?.total_value ?? 0;
    const equity =
      portfolio?.holdings.reduce((sum, holding) => sum + holding.market_value, 0) ?? 0;
    const cash = portfolio?.cash ?? 0;
    return {
      equity: total ? (equity / total) * 100 : 0,
      cash: total ? (cash / total) * 100 : 0,
    };
  }, [portfolio]);

  async function handleRun() {
    setRunning(true);
    setMessage("");
    try {
      const result = await runWeeklyReview(new Date().toISOString());
      setLatestRun(result);
      setMessage("体检已完成");
    } catch (error) {
      setMessage(errorMessage(error));
    } finally {
      setRunning(false);
    }
  }

  const recommendation = latestRun?.recommendation;
  const gaps = latestRun?.findings.flatMap((finding) => finding.data_gaps) ?? [];
  const evidenceViews = evidence.map(evidenceToView);
  const asOf = latestRun?.run.analysis_as_of ?? portfolio?.as_of;

  return (
    <div className="page overview-page">
      <PageHeader
        eyebrow="WEEKLY REVIEW · LIVE"
        title="每周组合体检"
        description="组合、证据和建议均来自当前 FastAPI 数据库；结论仅使用分析截止时点前可获得的信息。"
        actions={
          <>
            <span className="as-of">
              {asOf ? `分析截止 · ${formatDateTime(asOf)}` : "尚未运行"}
            </span>
            <button className="primary-button" onClick={handleRun} disabled={running}>
              {running ? "运行中…" : "运行新体检"}
            </button>
          </>
        }
      />

      <RunProgress current={running ? 2 : latestRun ? 5 : 0} />
      {loading ? <p className="live-message" role="status">正在连接 WealthPilot API…</p> : null}
      {message ? <p className="live-message" role="status">{message}</p> : null}

      <div className="overview-grid">
        <div className="primary-column">
          <section className="verdict-band">
            <div>
              <span className="eyebrow">CIO RECOMMENDATION</span>
              <div className="verdict-title">
                <span className="grade-mark">
                  {recommendation ? gradeLabels[recommendation.grade] : "待运行"}
                </span>
                <h2>{recommendation?.thesis ?? "导入持仓并运行周报后生成组合结论。"}</h2>
              </div>
            </div>
            <div className="confidence">
              <span>结论置信度</span>
              <strong>{recommendation ? `${Math.round(recommendation.confidence * 100)}%` : "—"}</strong>
            </div>
          </section>

          <section className="allocation-section">
            <div className="section-heading">
              <div><span className="eyebrow">ALLOCATION</span><h2>资产配置</h2></div>
              <span className="section-note">
                组合净值 {portfolio ? formatCurrency(portfolio.total_value, portfolio.base_currency) : "—"}
              </span>
            </div>
            <div className="allocation-strip" aria-label="资产配置">
              <span style={{ width: `${allocation.equity}%` }} className="allocation-equity" />
              <span style={{ width: `${allocation.cash}%` }} className="allocation-cash" />
            </div>
            <div className="allocation-legend">
              <span><i className="dot equity" />证券 {allocation.equity.toFixed(1)}%</span>
              <span><i className="dot cash" />现金 {allocation.cash.toFixed(1)}%</span>
            </div>
          </section>

          <section className="holdings-section">
            <div className="section-heading">
              <div><span className="eyebrow">POSITIONS</span><h2>当前持仓</h2></div>
              <a href="/portfolio">查看全部 <ArrowUpRight size={14} /></a>
            </div>
            <div className="data-table-wrap">
              <table className="data-table">
                <thead><tr><th>证券</th><th>市场</th><th>市值</th><th>权重</th><th>成本</th></tr></thead>
                <tbody>
                  {(portfolio?.holdings ?? []).slice(0, 5).map((holding) => (
                    <tr key={`${holding.market}-${holding.ticker}`}>
                      <td><strong>{holding.ticker}</strong><small>{holding.name}</small></td>
                      <td>{marketLabels[holding.market]}</td>
                      <td className="mono">{formatCurrency(holding.market_value, holding.currency)}</td>
                      <td className="mono">
                        {portfolio?.total_value ? `${((holding.market_value / portfolio.total_value) * 100).toFixed(1)}%` : "—"}
                      </td>
                      <td className="mono">{holding.cost_basis == null ? "—" : formatCurrency(holding.cost_basis, holding.currency)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!portfolio ? <p className="empty-state">尚未导入持仓快照。</p> : null}
            </div>
          </section>

          <section className="gap-section">
            <div className="section-heading">
              <div><span className="eyebrow">GOVERNANCE</span><h2>证据缺口</h2></div>
              <ShieldAlert size={18} aria-hidden="true" />
            </div>
            <ul className="lined-list">
              {(gaps.length ? gaps : ["当前运行未记录证据缺口。"] ).map((gap, index) => (
                <li key={`${gap}-${index}`}><span>{String(index + 1).padStart(2, "0")}</span><p>{gap}</p></li>
              ))}
            </ul>
          </section>
        </div>
        <aside className="context-column">
          <EvidenceInspector items={evidenceViews} />
          <section className="action-register">
            <div className="section-heading"><div><span className="eyebrow">NEXT ACTIONS</span><h2>行动清单</h2></div></div>
            <ol>
              {(recommendation?.next_actions ?? ["运行周报后生成行动清单。"] ).map((action) => (
                <li key={action}><span>触发式</span>{action}</li>
              ))}
            </ol>
          </section>
        </aside>
      </div>
    </div>
  );
}
