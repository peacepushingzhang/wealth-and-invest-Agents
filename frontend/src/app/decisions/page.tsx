"use client";

import { useEffect, useState } from "react";

import { PageHeader } from "@/components/page-header";
import { listDecisions, type DecisionLog } from "@/lib/api";
import { actionLabels, errorMessage, formatDateTime } from "@/lib/presentation";

export default function DecisionsPage() {
  const [decisions, setDecisions] = useState<DecisionLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    listDecisions()
      .then((items) => active && setDecisions(items))
      .catch((error) => active && setMessage(errorMessage(error)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="page">
      <PageHeader
        eyebrow="DECISION JOURNAL · LIVE"
        title="决策复盘"
        description="建议、人工决定与后续结果分开保存；Reviewer 只总结模式，不改写历史。"
      />
      {loading ? <p className="live-message" role="status">正在读取决策记录…</p> : null}
      {message ? <p className="live-message" role="status">{message}</p> : null}
      <section className="plain-section">
        <div className="section-heading">
          <div><span className="eyebrow">LOG</span><h2>决策记录</h2></div>
          <span className="section-note">{decisions.length} 条</span>
        </div>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead><tr><th>记录时间</th><th>建议 ID</th><th>我的决定</th><th>理由</th><th>实际行动</th></tr></thead>
            <tbody>
              {decisions.map((decision) => (
                <tr key={decision.decision_id}>
                  <td className="mono">{formatDateTime(decision.recorded_at)}</td>
                  <td><strong className="mono">{decision.recommendation_id.slice(0, 12)}</strong></td>
                  <td><span className={decision.user_action === "deferred" ? "status-watch" : "status-maintain"}>{actionLabels[decision.user_action]}</span></td>
                  <td>{decision.rationale}</td>
                  <td>{decision.actual_action ?? "待观察"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!loading && !decisions.length ? <p className="empty-state">尚无人工决策记录。</p> : null}
        </div>
      </section>
      <section className="review-note">
        <span className="eyebrow">REVIEWER NOTE</span>
        <h2>复盘只基于已保存的决策与后续正式数据</h2>
        <p>在观察窗口结束前保持 pending_outcome，不以短期价格波动替代决策质量评估。</p>
      </section>
    </div>
  );
}
