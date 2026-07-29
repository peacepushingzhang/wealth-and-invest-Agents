import { ArrowUpRight, ShieldAlert } from "lucide-react";

import { EvidenceInspector } from "@/components/evidence-inspector";
import { PageHeader } from "@/components/page-header";
import { RunProgress } from "@/components/run-progress";
import { demoEvidence, holdings } from "@/data/demo";

export default function WeeklyOverview() {
  return (
    <div className="page overview-page">
      <PageHeader
        eyebrow="WEEKLY REVIEW · 2026 W31"
        title="每周组合体检"
        description="基于 2026-07-28 20:00 CST 前可获得的信息；晚于该时点的披露已排除。"
        actions={
          <>
            <span className="as-of">分析截止 · 07/28 20:00</span>
            <button className="primary-button">运行新体检</button>
          </>
        }
      />

      <RunProgress />

      <div className="overview-grid">
        <div className="primary-column">
          <section className="verdict-band">
            <div>
              <span className="eyebrow">CIO RECOMMENDATION</span>
              <div className="verdict-title">
                <span className="grade-mark">观察</span>
                <h2>组合风险仍在 IPS 边界内，暂不触发再平衡候选</h2>
              </div>
            </div>
            <div className="confidence">
              <span>结论置信度</span>
              <strong>74%</strong>
            </div>
          </section>

          <section className="allocation-section">
            <div className="section-heading">
              <div>
                <span className="eyebrow">ALLOCATION</span>
                <h2>资产配置偏离</h2>
              </div>
              <span className="section-note">组合净值 ¥860,000</span>
            </div>
            <div className="allocation-strip" aria-label="资产配置">
              <span style={{ width: "59.2%" }} className="allocation-equity" />
              <span style={{ width: "16.6%" }} className="allocation-bond" />
              <span style={{ width: "24.2%" }} className="allocation-cash" />
            </div>
            <div className="allocation-legend">
              <span><i className="dot equity" />权益 59.2% <small>目标 60%</small></span>
              <span><i className="dot bond" />固收 16.6% <small>目标 20%</small></span>
              <span><i className="dot cash" />现金 24.2% <small>目标 20%</small></span>
            </div>
          </section>

          <section className="holdings-section">
            <div className="section-heading">
              <div>
                <span className="eyebrow">POSITIONS</span>
                <h2>持仓关注项</h2>
              </div>
              <a href="/portfolio">查看全部 <ArrowUpRight size={14} /></a>
            </div>
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>证券</th>
                    <th>市场</th>
                    <th>市值</th>
                    <th>权重</th>
                    <th>周变化</th>
                    <th>结论</th>
                  </tr>
                </thead>
                <tbody>
                  {holdings.slice(0, 3).map((holding) => (
                    <tr key={holding.ticker}>
                      <td><strong>{holding.ticker}</strong><small>{holding.name}</small></td>
                      <td>{holding.market}</td>
                      <td className="mono">{holding.value}</td>
                      <td className="mono">{holding.weight}</td>
                      <td className="mono">{holding.change}</td>
                      <td><span className={holding.status === "观察" ? "status-watch" : "status-maintain"}>{holding.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="gap-section">
            <div className="section-heading">
              <div>
                <span className="eyebrow">GOVERNANCE</span>
                <h2>证据缺口</h2>
              </div>
              <ShieldAlert size={18} aria-hidden="true" />
            </div>
            <ul className="lined-list">
              <li><span>01</span><p>部分 A 股公司互动问答缺少同期正式公告验证，暂不提升证据等级。</p></li>
              <li><span>02</span><p>AAPL 下一期指引仍依赖管理层口径，需在新 10-Q 披露后复核。</p></li>
            </ul>
          </section>
        </div>
        <aside className="context-column">
          <EvidenceInspector items={demoEvidence} />
          <section className="action-register">
            <div className="section-heading">
              <div>
                <span className="eyebrow">NEXT ACTIONS</span>
                <h2>行动清单</h2>
              </div>
            </div>
            <ol>
              <li><span>08/02</span>补充月末组合快照</li>
              <li><span>触发式</span>AAPL 权重越过 25% 时重跑风险委员会</li>
              <li><span>披露后</span>用正式公告复核管理层需求表述</li>
            </ol>
          </section>
        </aside>
      </div>
    </div>
  );
}
