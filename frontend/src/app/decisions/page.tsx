import { PageHeader } from "@/components/page-header";

const decisions = [
  { date: "2026-07-28", target: "组合", recommendation: "观察", decision: "保持配置", outcome: "待复盘" },
  { date: "2026-07-21", target: "AAPL", recommendation: "研究", decision: "补充证据", outcome: "证据已补齐" },
  { date: "2026-07-14", target: "510300", recommendation: "维持", decision: "不调整", outcome: "符合预期" },
];

export default function DecisionsPage() {
  return (
    <div className="page">
      <PageHeader
        eyebrow="DECISION JOURNAL"
        title="决策复盘"
        description="建议、实际决定与后续结果分开保存，Reviewer 只总结模式，不改写历史。"
      />
      <section className="plain-section">
        <div className="section-heading"><div><span className="eyebrow">LOG</span><h2>决策记录</h2></div><span className="section-note">3 条</span></div>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead><tr><th>日期</th><th>对象</th><th>系统建议</th><th>我的决定</th><th>复盘状态</th></tr></thead>
            <tbody>
              {decisions.map((decision) => (
                <tr key={`${decision.date}-${decision.target}`}>
                  <td className="mono">{decision.date}</td>
                  <td><strong>{decision.target}</strong></td>
                  <td>{decision.recommendation}</td>
                  <td>{decision.decision}</td>
                  <td><span className={decision.outcome === "待复盘" ? "status-watch" : "status-maintain"}>{decision.outcome}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section className="review-note">
        <span className="eyebrow">REVIEWER NOTE</span>
        <h2>近期决策中，等待正式披露验证的纪律执行良好</h2>
        <p>仍需关注“组合整体未超限”掩盖单一风险因子集中度的问题。下一次周报将新增穿透后科技因子暴露。</p>
      </section>
    </div>
  );
}
