import { PageHeader } from "@/components/page-header";

const sourceGroups = [
  { tier: "S1", title: "官方披露与原始数据", sources: "巨潮、沪深交易所、SEC EDGAR、公司 IR、统计局、人民银行、海关、FRED", state: "5 已连接 / 4 导入模式" },
  { tier: "S2", title: "管理层原声", sources: "e互动、互动易、业绩会、全景网", state: "官方链接 / PDF 导入" },
  { tier: "S3", title: "结构化市场数据", sources: "Tushare、yfinance、Alpha Vantage、CSV", state: "2 已连接" },
  { tier: "S4", title: "新闻", sources: "事件发现与持仓关联", state: "按需" },
  { tier: "S5", title: "社区情绪", sources: "Reddit、StockTwits", state: "默认关闭" },
];

export default function SourcesPage() {
  return (
    <div className="page">
      <PageHeader
        eyebrow="DATA GOVERNANCE"
        title="数据源设置"
        description="来源等级决定证据权限。正式公告优先于问答与新闻，所有降级都显式记录。"
      />
      <section className="plain-section">
        <div className="source-list">
          {sourceGroups.map((group) => (
            <div className="source-row" key={group.tier}>
              <span className={`tier tier-${group.tier.toLowerCase()}`}>{group.tier}</span>
              <div><h2>{group.title}</h2><p>{group.sources}</p></div>
              <span className="source-state">{group.state}</span>
              <button className="text-button">配置</button>
            </div>
          ))}
        </div>
      </section>
      <section className="review-note">
        <span className="eyebrow">SECRETS</span>
        <h2>密钥仅从后端环境变量读取</h2>
        <p>TUSHARE_TOKEN、ALPHA_VANTAGE_API_KEY 等不会进入浏览器、日志或 Demo 数据库。</p>
      </section>
    </div>
  );
}
