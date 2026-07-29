import { PageHeader } from "@/components/page-header";
import { agents } from "@/data/agents";

export default function AgentsPage() {
  return (
    <div className="page">
      <PageHeader
        eyebrow="AGENT REGISTRY · V0.1"
        title="Agent Registry"
        description="每个 Agent 的输入、输出、证据权限与非职责范围固定登记；后续修改按 agent_id 定位。"
      />
      <section className="plain-section registry-section">
        <div className="section-heading">
          <div><span className="eyebrow">CATALOG</span><h2>职责目录</h2></div>
          <span className="section-note">18 个稳定 Agent</span>
        </div>
        <div className="registry-table-wrap">
          <table className="data-table registry-table">
            <thead><tr><th>Agent ID</th><th>职责</th><th>输入</th><th>输出</th><th>非职责 / 修改入口</th></tr></thead>
            <tbody>
              {agents.map((agent) => (
                <tr key={agent.id} data-testid="agent-row">
                  <td><strong className="mono">{agent.id}</strong><small>{agent.label}</small></td>
                  <td>{agent.responsibility}</td>
                  <td>{agent.input}</td>
                  <td>{agent.output}</td>
                  <td><span className="boundary">{agent.boundary}</span><small>修改入口 · registry.py / {agent.id}</small></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
