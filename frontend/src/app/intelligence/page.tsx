import { PageHeader } from "@/components/page-header";
import { intelligenceItems } from "@/data/demo";

export default function IntelligencePage() {
  return (
    <div className="page">
      <PageHeader
        eyebrow="DAILY INTELLIGENCE · 07:30 CST"
        title="每日情报"
        description="只呈现与持仓和 IPS 有关的新增事实、管理层表述与待验证线索。"
        actions={<button className="primary-button">立即运行</button>}
      />
      <div className="two-column">
        <section className="plain-section">
          <div className="section-heading">
            <div><span className="eyebrow">TIMELINE</span><h2>今日新增</h2></div>
            <span className="section-note">3 个事件簇</span>
          </div>
          <ol className="timeline">
            {intelligenceItems.map((item) => (
              <li key={item.time}>
                <time>{item.time}</time>
                <span className="timeline-line" aria-hidden="true" />
                <div>
                  <span className="event-meta">{item.scope} · {item.tier}</span>
                  <h3>{item.title}</h3>
                  <p>{item.detail}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>
        <aside className="filter-rail">
          <span className="eyebrow">FILTERS</span>
          <h2>情报门禁</h2>
          <dl>
            <div><dt>正式来源</dt><dd>2</dd></div>
            <div><dt>管理层原声</dt><dd>1</dd></div>
            <div><dt>待验证新闻</dt><dd>0</dd></div>
            <div><dt>已排除过期数据</dt><dd>4</dd></div>
          </dl>
          <p>新闻与社区情绪仅用于事件发现，不可单独提升建议等级。</p>
        </aside>
      </div>
    </div>
  );
}
