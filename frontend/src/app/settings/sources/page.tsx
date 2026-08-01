"use client";

import { useEffect, useState } from "react";

import { PageHeader } from "@/components/page-header";
import {
  getIntegrationStatus,
  type IntegrationStatus,
  type ProviderStatus,
} from "@/lib/api";
import { errorMessage } from "@/lib/presentation";

const providerLabels: Record<string, string> = {
  manual_official: "官方文档导入",
  sec_edgar: "SEC EDGAR",
  fred: "FRED / ALFRED",
  tushare: "Tushare",
  yfinance: "yfinance",
};

const runtimeLabels: Record<string, string> = {
  deterministic: "确定性证据引擎",
  tradingagents: "TradingAgents 模型引擎",
};

function readiness(provider: ProviderStatus): string {
  if (!provider.available) return "依赖不可用";
  if (!provider.configured) return "需要配置";
  return "可运行";
}

export default function SourcesPage() {
  const [status, setStatus] = useState<IntegrationStatus | null>(null);
  const [message, setMessage] = useState("正在读取后端配置…");

  useEffect(() => {
    getIntegrationStatus()
      .then((nextStatus) => {
        setStatus(nextStatus);
        setMessage("");
      })
      .catch((error) => setMessage(errorMessage(error)));
  }, []);

  return (
    <div className="page">
      <PageHeader
        eyebrow="DATA GOVERNANCE"
        title="数据源设置"
        description="这里展示后端实际配置状态。只检查配置与本地依赖，不在页面加载时请求外部服务。"
      />

      {message && <p className="live-message" role="status">{message}</p>}

      {status && (
        <>
          <section className="review-note runtime-status">
            <span className="eyebrow">RESEARCH RUNTIME</span>
            <div className="runtime-heading">
              <div>
                <h2>{runtimeLabels[status.runtime.runtime_id] ?? status.runtime.runtime_id}</h2>
                <p>
                  {status.runtime.ready
                    ? "运行条件已满足。个股研究仍受证据门禁约束。"
                    : `尚未就绪：${status.runtime.detail}`}
                </p>
              </div>
              <span className={`source-state ${status.runtime.ready ? "is-ready" : "is-pending"}`}>
                {status.runtime.ready ? "可运行" : "未就绪"}
              </span>
            </div>
          </section>

          <section className="plain-section">
            <div className="source-list">
              {status.providers.map((provider) => (
                <div className="source-row" key={provider.provider_id}>
                  <span className={`tier tier-${provider.tier.slice(0, 2).toLowerCase()}`}>
                    {provider.tier}
                  </span>
                  <div>
                    <h2>{providerLabels[provider.provider_id] ?? provider.provider_id}</h2>
                    <p>{provider.detail}</p>
                  </div>
                  <span
                    className={`source-state ${provider.available && provider.configured ? "is-ready" : "is-pending"}`}
                  >
                    {readiness(provider)}
                  </span>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      <section className="review-note">
        <span className="eyebrow">SECRETS</span>
        <h2>密钥仅从后端环境变量读取</h2>
        <p>页面只收到布尔状态和变量名称；密钥值不会进入浏览器、日志或 Demo 数据库。</p>
      </section>
    </div>
  );
}
