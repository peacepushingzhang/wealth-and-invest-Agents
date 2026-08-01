"use client";

import { useEffect, useState } from "react";

import { PageHeader } from "@/components/page-header";
import { listAgents, type AgentDefinition } from "@/lib/api";
import { errorMessage } from "@/lib/presentation";

export default function AgentsPage() {
  const [agents, setAgents] = useState<AgentDefinition[]>([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    listAgents()
      .then((items) => active && setAgents(items))
      .catch((error) => active && setMessage(errorMessage(error)));
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="page">
      <PageHeader
        eyebrow="AGENT REGISTRY · LIVE"
        title="Agent Registry"
        description="职责、输入输出、证据权限和非职责范围直接读取后端 Registry；后续修改按 agent_id 定位。"
      />
      {message ? <p className="live-message" role="status">{message}</p> : null}
      <section className="plain-section registry-section">
        <div className="section-heading">
          <div><span className="eyebrow">CATALOG</span><h2>职责目录</h2></div>
          <span className="section-note">{agents.length} 个稳定 Agent</span>
        </div>
        <div className="registry-table-wrap">
          <table className="data-table registry-table">
            <thead><tr><th>Agent ID</th><th>职责</th><th>输入</th><th>输出</th><th>非职责 / 修改入口</th></tr></thead>
            <tbody>
              {agents.map((agent) => (
                <tr key={agent.agent_id} data-testid="agent-row">
                  <td><strong className="mono">{agent.agent_id}</strong><small>{agent.display_name}</small></td>
                  <td>{agent.responsibility}</td>
                  <td>{agent.input_contract}<small>{agent.evidence_tiers.join(" / ") || "组合约束"}</small></td>
                  <td>{agent.output_contract}</td>
                  <td><span className="boundary">{agent.non_goals.join("；")}</span><small>修改入口 · registry.py / {agent.agent_id}</small></td>
                </tr>
              ))}
            </tbody>
          </table>
          {!agents.length && !message ? <p className="empty-state">正在加载 Agent Registry…</p> : null}
        </div>
      </section>
    </div>
  );
}
