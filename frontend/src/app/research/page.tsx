"use client";

import { Search } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";

import { EvidenceInspector } from "@/components/evidence-inspector";
import { PageHeader } from "@/components/page-header";
import { RunProgress } from "@/components/run-progress";
import {
  listEvidence,
  listRuns,
  runSecurityResearch,
  saveDecision,
  type EvidenceItem,
  type Market,
  type WorkflowResult,
} from "@/lib/api";
import { errorMessage, evidenceToView, gradeLabels } from "@/lib/presentation";

export default function ResearchPage() {
  const [target, setTarget] = useState("");
  const [market, setMarket] = useState<Market>("US");
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [run, setRun] = useState<WorkflowResult | null>(null);
  const [running, setRunning] = useState(false);
  const [rationale, setRationale] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([listEvidence(), listRuns("security_research", 1)])
      .then(([nextEvidence, runs]) => {
        if (!active) return;
        setEvidence(nextEvidence);
        setRun(runs[0] ?? null);
      })
      .catch((error) => active && setMessage(errorMessage(error)));
    return () => {
      active = false;
    };
  }, []);

  async function handleResearch(event: FormEvent) {
    event.preventDefault();
    const normalizedTarget = target.trim().toUpperCase();
    if (!normalizedTarget) {
      setMessage("请输入证券代码。");
      return;
    }
    setRunning(true);
    setMessage("");
    try {
      const result = await runSecurityResearch({
        target: normalizedTarget,
        market,
        analysis_as_of: new Date().toISOString(),
        include_sentiment: false,
        historical: false,
      });
      setRun(result);
      setMessage("证券研究已完成");
    } catch (error) {
      setMessage(errorMessage(error));
    } finally {
      setRunning(false);
    }
  }

  async function handleDecision(event: FormEvent) {
    event.preventDefault();
    if (!run?.recommendation || !rationale.trim()) {
      setMessage("请填写决策理由。");
      return;
    }
    try {
      await saveDecision({
        recommendation_id: run.recommendation.recommendation_id,
        recorded_at: new Date().toISOString(),
        user_action: "deferred",
        rationale: rationale.trim(),
      });
      setMessage("决策已记录");
      setRationale("");
    } catch (error) {
      setMessage(errorMessage(error));
    }
  }

  const recommendation = run?.recommendation;
  const bull = run?.findings.find((finding) => finding.agent_id === "bull_researcher");
  const bear = run?.findings.find((finding) => finding.agent_id === "bear_researcher");
  const riskFindings = run?.findings.filter((finding) => finding.agent_id.startsWith("risk_")) ?? [];
  const visibleEvidence = evidence.filter(
    (item) => !run || item.ticker_or_scope === run.run.target || item.ticker_or_scope === "GLOBAL",
  );

  return (
    <div className="page">
      <PageHeader
        eyebrow="SECURITY RESEARCH · LIVE"
        title="证券研究"
        description="地区、基本面、财报、管理层与新闻 Agents 先行，多空辩论通过证据门禁后启动。"
        actions={
          <form className="research-controls" onSubmit={handleResearch}>
            <label className="research-input">
              <Search size={16} />
              <input
                aria-label="输入证券代码"
                placeholder="输入代码，如 AAPL"
                value={target}
                onChange={(event) => setTarget(event.target.value)}
              />
            </label>
            <select aria-label="选择市场" value={market} onChange={(event) => setMarket(event.target.value as Market)}>
              <option value="US">美股</option>
              <option value="CN">A股</option>
              <option value="ETF">ETF</option>
              <option value="GLOBAL">全球</option>
            </select>
            <button className="primary-button" type="submit" disabled={running}>
              {running ? "研究中…" : "开始研究"}
            </button>
          </form>
        }
      />
      <RunProgress current={running ? 2 : run ? 5 : 0} />
      {message ? <p className="live-message" role="status">{message}</p> : null}
      <div className="overview-grid">
        <div className="primary-column">
          <section className="research-verdict">
            <span className="grade-mark">{recommendation ? gradeLabels[recommendation.grade] : "待研究"}</span>
            <div>
              <span className="eyebrow">{run?.run.target ?? "SECURITY"} · RESEARCH VERDICT</span>
              <h2>{recommendation?.thesis ?? "输入证券代码后启动研究。"}</h2>
            </div>
            <strong className="mono">{recommendation ? `${Math.round(recommendation.confidence * 100)}%` : "—"}</strong>
          </section>
          <div className="debate-grid">
            <section>
              <span className="debate-label bull">BULL CASE</span>
              <h2>{bull?.summary ?? "等待多头 Agent 输出"}</h2>
              <ul className="lined-list compact">
                {(bull?.data_gaps.length ? bull.data_gaps : ["仅展示有证据引用的多头结论。"] ).map((item) => (
                  <li key={item}><span>+</span><p>{item}</p></li>
                ))}
              </ul>
            </section>
            <section>
              <span className="debate-label bear">BEAR CASE</span>
              <h2>{bear?.summary ?? "等待空头 Agent 输出"}</h2>
              <ul className="lined-list compact">
                {(bear?.data_gaps.length ? bear.data_gaps : ["仅展示有证据引用的空头结论。"] ).map((item) => (
                  <li key={item}><span>−</span><p>{item}</p></li>
                ))}
              </ul>
            </section>
          </div>
          <section className="plain-section">
            <div className="section-heading"><div><span className="eyebrow">RISK COMMITTEE</span><h2>三方风险意见</h2></div></div>
            <div className="risk-band">
              {riskFindings.length ? riskFindings.map((finding) => (
                <div key={finding.finding_id}>
                  <span>{finding.agent_id.replace("risk_", "")}</span>
                  <strong>{finding.summary}</strong>
                  <small>置信度 {Math.round(finding.confidence * 100)}%</small>
                </div>
              )) : <p className="empty-state">研究完成后显示风险委员会意见。</p>}
            </div>
          </section>
          {recommendation ? (
            <form className="decision-form" onSubmit={handleDecision}>
              <div><span className="eyebrow">HUMAN DECISION</span><h2>记录人工决定</h2></div>
              <textarea
                aria-label="决策理由"
                placeholder="说明接受、修改、拒绝或暂缓的理由"
                value={rationale}
                onChange={(event) => setRationale(event.target.value)}
              />
              <button className="secondary-button" type="submit">记录为暂缓</button>
            </form>
          ) : null}
        </div>
        <aside className="context-column">
          <EvidenceInspector items={visibleEvidence.map(evidenceToView)} />
        </aside>
      </div>
    </div>
  );
}
