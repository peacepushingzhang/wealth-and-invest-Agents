# WealthPilot Agent 职责目录

Agent 的唯一定位键是 `agent_id`。后续提出修改时，直接引用该 ID，例如：
“调整 `earnings_interpreter` 的会计异常规则”或“让 `sentiment` 只在美股个股研究启用”。

统一输入基于 `WorkflowContext`、IPS、组合快照和通过截止日门禁的 `EvidenceItem`；
常规输出为 `AgentFinding`，裁判、CIO 和复盘 Agent 使用专门输出模型。

| Agent ID | 职责 | 主要输入 | 输出 | 启用条件 / 非职责 |
|---|---|---|---|---|
| `wealth_planner` | 现金流、负债、备用金、期限和可投资资金边界 | IPS、资产负债、现金流 | 财富约束 Finding | 周报；不选择具体证券 |
| `investment_strategist` | IPS、长期配置、再平衡带宽和组合约束 | 财富边界、组合快照 | 配置偏离 Finding | 周报；不得绕过 IPS |
| `cn_equity_analyst` | A 股公告、问询、政策和制度风险 | CN 市场 S1–S4 | 地区研究 Finding | 组合/标的含 A 股；公告优先 |
| `us_equity_analyst` | SEC、公司 IR、美国宏观与制度信息 | US 市场 S1–S4 | 地区研究 Finding | 组合/标的含美股；SEC 优先 |
| `fundamentals_valuation` | 盈利质量、资产负债、现金流、估值和同业 | S1 财务、S3 市场数据 | 基本面估值 Finding | 周报/个股；衍生估值不得冒充事实 |
| `earnings_interpreter` | 同比环比、预期差、指引、非经常项和会计异常 | 财报、业绩会 S1–S3 | 财报 Finding | 有新财报时；禁止未来披露 |
| `management_voice` | IR、e互动、互动易、业绩会口径变化 | S2 管理层原声 | `management_claim` Finding | 有新增原声；不得标为 verified_fact |
| `news_macro` | 公司事件、宏观/行业数据聚类与持仓关联 | S1/S2/S4 | 事件簇 Finding | 三种工作流；转载量不提高置信度 |
| `market_technical` | 趋势、波动率、流动性与异常成交 | S3 行情 | 辅助市场 Finding | 异常阈值触发；不单独改变长期策略 |
| `sentiment` | 当前社区讨论强度与分歧 | S5 社区信号 | 情绪 Finding | 用户要求/异常热度；历史运行禁用 |
| `bull_researcher` | 基于同一证据集构建多头论证 | 研究 Findings、证据 | 多头 Finding | 个股研究；不得忽略反证 |
| `bear_researcher` | 基于同一证据集构建空头论证 | 研究 Findings、证据 | 空头 Finding | 个股研究；不得虚构风险 |
| `research_judge` | 比较多空证据、识别分歧并形成证券结论 | 多空 Findings、冲突与缺口 | `ResearchVerdict` | 个股研究；不得隐藏数据缺口 |
| `risk_aggressive` | 从收益机会与风险承受上限评估组合影响 | 裁决、IPS、组合 | 进取风险 Finding | 周报/个股；不得突破回撤约束 |
| `risk_conservative` | 从永久损失、流动性与极端情景评估 | 裁决、组合暴露 | 保守风险 Finding | 周报/个股；不把全部波动当永久损失 |
| `risk_neutral` | 从基准配置、相关性和风险预算评估 | IPS、组合、风险意见 | 中性风险 Finding | 周报/个股；不得忽略 IPS |
| `cio` | 汇总研究与风控，形成四级建议和复查条件 | 全部 Findings、证据 | `PortfolioRecommendation` | 周报/个股；禁止 BUY/SELL/HOLD 指令 |
| `reviewer` | 比较当时证据、用户决定与后续结果 | `DecisionLog`、后续正式数据 | `ReviewOutcome` | 有观察窗口；禁止结果倒推 |

## 修改入口

| 想修改的内容 | 代码入口 | 应同步的测试/页面 |
|---|---|---|
| Agent 名称、职责、证据权限、启用描述 | `src/wealthpilot/agents/registry.py` | `tests/agents/test_registry.py`、`frontend/src/data/agents.ts` |
| 日报/周报/个股的实际路由顺序 | `src/wealthpilot/graphs/workflows.py` | `tests/graphs/test_workflows.py` |
| 输入输出字段和建议约束 | `src/wealthpilot/domain/models.py` | `tests/domain/test_models.py` |
| 截止日、冲突与来源优先级 | `src/wealthpilot/domain/evidence.py` | `tests/domain/test_evidence_policy.py` |
| Agent Registry API | `src/wealthpilot/api.py` 的 `/agents` | `tests/api/test_api.py` |
| Registry 页面呈现 | `frontend/src/app/agents/page.tsx` | `frontend/src/app/agents/page.test.tsx` |
| TradingAgents 输出到 Agent 的映射 | `src/wealthpilot/adapters/tradingagents.py` | `tests/adapters/test_tradingagents_gateway.py` |
| 外部模型启用与证据门禁 | `src/wealthpilot/integrations.py`、`src/wealthpilot/graphs/workflows.py` | `tests/graphs/test_workflows.py` |

所有 Agent 共享三条硬约束：不补造缺失数据、不泄露密钥或 Live 持仓、不生成无条件交易
指令。
