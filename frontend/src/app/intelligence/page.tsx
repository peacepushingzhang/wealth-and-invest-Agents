"use client";

import { useEffect, useState } from "react";

import { PageHeader } from "@/components/page-header";
import { listRuns, runDailyIntelligence, type WorkflowResult } from "@/lib/api";
import { errorMessage, formatDateTime } from "@/lib/presentation";

export default function IntelligencePage() {
  const [run, setRun] = useState<WorkflowResult | null>(null);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    listRuns("daily_intelligence", 1)
      .then((runs) => active && setRun(runs[0] ?? null))
      .catch((error) => active && setMessage(errorMessage(error)));
    return () => {
      active = false;
    };
  }, []);

  async function handleRun() {
    setRunning(true);
    setMessage("");
    try {
      const result = await runDailyIntelligence(new Date().toISOString());
      setRun(result);
      setMessage("每日情报已更新");
    } catch (error) {
      setMessage(errorMessage(error));
    } finally {
      setRunning(false);
    }
  }

  const completeCount = run?.findings.filter((finding) => finding.status === "complete").length ?? 0;
  const gapCount = run?.findings.filter((finding) => finding.status === "no_data").length ?? 0;
  const failedCount = run?.findings.filter((finding) => finding.status === "failed").length ?? 0;

  return (
    <div className="page">
      <PageHeader
        eyebrow="DAILY INTELLIGENCE · LIVE"
        title="每日情报"
        description="只呈现与当前持仓相关的 Agent 发现；无数据和失败状态会原样保留，不由模型补造。"
        actions={
          <button className="primary-button" onClick={handleRun} disabled={running}>
            {running ? "运行中…" : "立即运行"}
          </button>
        }
      />
      {message ? <p className="live-message" role="status">{message}</p> : null}
      <div className="two-column">
        <section className="plain-section">
          <div className="section-heading">
            <div><span className="eyebrow">TIMELINE</span><h2>最近一次运行</h2></div>
            <span className="section-note">{run ? formatDateTime(run.run.analysis_as_of) : "尚未运行"}</span>
          </div>
          <ol className="timeline">
            {(run?.findings ?? []).map((finding, index) => (
              <li key={finding.finding_id}>
                <time>{String(index + 1).padStart(2, "0")}</time>
                <span className="timeline-line" aria-hidden="true" />
                <div>
                  <span className="event-meta">{finding.agent_id} · {finding.status.toUpperCase()}</span>
                  <h3>{finding.summary}</h3>
                  <p>
                    置信度 {Math.round(finding.confidence * 100)}%
                    {finding.data_gaps.length ? ` · 缺口：${finding.data_gaps.join("；")}` : ""}
                  </p>
                </div>
              </li>
            ))}
          </ol>
          {!run ? <p className="empty-state">尚无每日情报记录。</p> : null}
        </section>
        <aside className="filter-rail">
          <span className="eyebrow">RUN GATE</span>
          <h2>运行状态</h2>
          <dl>
            <div><dt>完成</dt><dd>{completeCount}</dd></div>
            <div><dt>无数据</dt><dd>{gapCount}</dd></div>
            <div><dt>失败</dt><dd>{failedCount}</dd></div>
            <div><dt>激活 Agents</dt><dd>{run?.run.activated_agent_ids.length ?? 0}</dd></div>
          </dl>
          <p>新闻与社区情绪仅用于事件发现，不可单独提升建议等级。</p>
        </aside>
      </div>
    </div>
  );
}
