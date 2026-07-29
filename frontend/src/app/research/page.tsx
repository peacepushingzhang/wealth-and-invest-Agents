import { Search } from "lucide-react";

import { EvidenceInspector } from "@/components/evidence-inspector";
import { PageHeader } from "@/components/page-header";
import { RunProgress } from "@/components/run-progress";
import { demoEvidence } from "@/data/demo";

export default function ResearchPage() {
  return (
    <div className="page">
      <PageHeader
        eyebrow="SECURITY RESEARCH"
        title="证券研究"
        description="地区、基本面、财报、管理层与新闻 Agents 先行，多空辩论通过证据门禁后启动。"
        actions={
          <label className="research-input">
            <Search size={16} />
            <input aria-label="输入证券代码" placeholder="输入代码，如 AAPL" />
          </label>
        }
      />
      <RunProgress current={5} />
      <div className="overview-grid">
        <div className="primary-column">
          <section className="research-verdict">
            <span className="grade-mark">观察</span>
            <div><span className="eyebrow">AAPL · RESEARCH VERDICT</span><h2>增长质量尚可，但估值缓冲不足以覆盖指引不确定性</h2></div>
            <strong className="mono">72%</strong>
          </section>
          <div className="debate-grid">
            <section>
              <span className="debate-label bull">BULL CASE</span>
              <h2>服务收入提高现金流可见性</h2>
              <ul className="lined-list compact">
                <li><span>+</span><p>正式披露支持服务业务增速和毛利结构改善。</p></li>
                <li><span>+</span><p>资本回报纪律仍然稳定。</p></li>
              </ul>
            </section>
            <section>
              <span className="debate-label bear">BEAR CASE</span>
              <h2>硬件周期与估值形成双重约束</h2>
              <ul className="lined-list compact">
                <li><span>−</span><p>指引主要来自 management_claim，证据等级不足。</p></li>
                <li><span>−</span><p>当前倍数对利润率回落的容错较低。</p></li>
              </ul>
            </section>
          </div>
          <section className="plain-section">
            <div className="section-heading"><div><span className="eyebrow">RISK COMMITTEE</span><h2>三方风险意见</h2></div></div>
            <div className="risk-band">
              <div><span>进取</span><strong>保留上行观察</strong><small>不突破单一持仓上限</small></div>
              <div><span>中性</span><strong>维持基准权重</strong><small>等待新披露复核</small></div>
              <div><span>保守</span><strong>警惕估值回撤</strong><small>设置触发式重评条件</small></div>
            </div>
          </section>
        </div>
        <aside className="context-column"><EvidenceInspector items={demoEvidence} /></aside>
      </div>
    </div>
  );
}
