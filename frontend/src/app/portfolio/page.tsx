import { Download, Upload } from "lucide-react";

import { PageHeader } from "@/components/page-header";
import { holdings } from "@/data/demo";

export default function PortfolioPage() {
  return (
    <div className="page">
      <PageHeader
        eyebrow="PORTFOLIO · DEMO"
        title="持仓与资产边界"
        description="持仓快照与 IPS 分离保存；Demo 环境不读取真实组合数据库。"
        actions={
          <>
            <button className="secondary-button"><Download size={15} />CSV 模板</button>
            <button className="primary-button"><Upload size={15} />导入持仓</button>
          </>
        }
      />
      <section className="metric-row">
        <div><span>组合净值</span><strong>¥860,000</strong><small>截止 2026-07-28</small></div>
        <div><span>可投资资金</span><strong>¥651,800</strong><small>已扣除备用金</small></div>
        <div><span>备用金覆盖</span><strong>9.2 个月</strong><small>IPS 下限 9 个月</small></div>
        <div><span>最大单一持仓</span><strong>38.2%</strong><small>ETF 穿透前</small></div>
      </section>
      <section className="plain-section">
        <div className="section-heading">
          <div><span className="eyebrow">SNAPSHOT</span><h2>当前持仓</h2></div>
          <span className="section-note">4 项资产</span>
        </div>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead><tr><th>代码 / 名称</th><th>市场</th><th>市值</th><th>权重</th><th>变化</th><th>状态</th></tr></thead>
            <tbody>
              {holdings.map((holding) => (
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
    </div>
  );
}
