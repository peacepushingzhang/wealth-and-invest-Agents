"use client";

import { Download, Upload } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

import { PageHeader } from "@/components/page-header";
import {
  getCurrentPortfolio,
  getInvestmentPolicy,
  importPortfolioCsv,
  type InvestmentPolicyStatement,
  type PortfolioSnapshot,
} from "@/lib/api";
import { errorMessage, formatCurrency, formatDateTime, marketLabels } from "@/lib/presentation";

const csvTemplate =
  "data:text/csv;charset=utf-8," +
  encodeURIComponent(
    "ticker,name,market,asset_type,quantity,market_value,currency,cost_basis\nAAPL,Apple,US,equity,10,2200,USD,1800\n",
  );

export default function PortfolioPage() {
  const [portfolio, setPortfolio] = useState<PortfolioSnapshot | null>(null);
  const [ips, setIps] = useState<InvestmentPolicyStatement | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [importing, setImporting] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([getCurrentPortfolio(), getInvestmentPolicy()])
      .then(([nextPortfolio, nextIps]) => {
        if (!active) return;
        setPortfolio(nextPortfolio);
        setIps(nextIps);
      })
      .catch((error) => active && setMessage(errorMessage(error)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const maxWeight = useMemo(() => {
    if (!portfolio?.total_value) return 0;
    return Math.max(
      0,
      ...portfolio.holdings.map((holding) => holding.market_value / portfolio.total_value),
    );
  }, [portfolio]);

  async function handleImport(event: FormEvent) {
    event.preventDefault();
    if (!file) {
      setMessage("请先选择持仓 CSV。");
      return;
    }
    setImporting(true);
    setMessage("");
    try {
      const snapshot = await importPortfolioCsv(file, {
        asOf: new Date().toISOString(),
        cash: portfolio?.cash ?? 0,
        baseCurrency: portfolio?.base_currency ?? "CNY",
      });
      setPortfolio(snapshot);
      setMessage("持仓导入成功");
    } catch (error) {
      setMessage(errorMessage(error));
    } finally {
      setImporting(false);
    }
  }

  return (
    <div className="page">
      <PageHeader
        eyebrow="PORTFOLIO · LIVE"
        title="持仓与资产边界"
        description="当前快照和 IPS 从后端独立读取；CSV 导入后立即写入当前运行模式对应的数据库。"
        actions={
          <>
            <a className="secondary-button" href={csvTemplate} download="wealthpilot-portfolio.csv">
              <Download size={15} />CSV 模板
            </a>
          </>
        }
      />

      <form className="import-strip" onSubmit={handleImport}>
        <label className="file-picker">
          <Upload size={15} />
          <span>{file?.name ?? "选择持仓 CSV"}</span>
          <input
            type="file"
            accept=".csv,text/csv"
            aria-label="选择持仓 CSV"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
        </label>
        <button className="primary-button" type="submit" disabled={importing}>
          {importing ? "导入中…" : "导入持仓"}
        </button>
        {loading ? <span className="section-note">正在读取当前快照…</span> : null}
        {message ? <span className="live-message" role="status">{message}</span> : null}
      </form>

      <section className="metric-row">
        <div><span>组合净值</span><strong>{portfolio ? formatCurrency(portfolio.total_value, portfolio.base_currency) : "—"}</strong><small>{portfolio ? formatDateTime(portfolio.as_of) : "尚未导入"}</small></div>
        <div><span>证券资产</span><strong>{portfolio ? formatCurrency(portfolio.total_value - portfolio.cash, portfolio.base_currency) : "—"}</strong><small>不含现金</small></div>
        <div><span>备用金目标</span><strong>{ips ? `${ips.emergency_fund_months} 个月` : "未配置"}</strong><small>{ips ? `风险等级 ${ips.risk_score}/5` : "请先保存 IPS"}</small></div>
        <div><span>最大单一持仓</span><strong>{portfolio ? `${(maxWeight * 100).toFixed(1)}%` : "—"}</strong><small>ETF 穿透前</small></div>
      </section>

      <section className="plain-section">
        <div className="section-heading">
          <div><span className="eyebrow">SNAPSHOT</span><h2>当前持仓</h2></div>
          <span className="section-note">{portfolio?.holdings.length ?? 0} 项证券</span>
        </div>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead><tr><th>代码 / 名称</th><th>市场</th><th>数量</th><th>市值</th><th>权重</th><th>成本</th></tr></thead>
            <tbody>
              {(portfolio?.holdings ?? []).map((holding) => (
                <tr key={`${holding.market}-${holding.ticker}`}>
                  <td><strong>{holding.ticker}</strong><small>{holding.name}</small></td>
                  <td>{marketLabels[holding.market]}</td>
                  <td className="mono">{holding.quantity.toLocaleString("zh-CN")}</td>
                  <td className="mono">{formatCurrency(holding.market_value, holding.currency)}</td>
                  <td className="mono">{portfolio?.total_value ? `${((holding.market_value / portfolio.total_value) * 100).toFixed(1)}%` : "—"}</td>
                  <td className="mono">{holding.cost_basis == null ? "—" : formatCurrency(holding.cost_basis, holding.currency)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!portfolio && !loading ? <p className="empty-state">尚未导入持仓。请下载模板并上传 CSV。</p> : null}
        </div>
      </section>
    </div>
  );
}
