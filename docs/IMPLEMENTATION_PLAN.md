# WealthPilot MVP 执行方案

## 目标

构建一个本地优先、可追溯证据、面向长期基本面与 ETF 核心配置的个人投资决策工作台。
系统覆盖 A 股、美股和 ETF，提供每日情报、每周组合体检、个股深度研究与决策复盘，
但不连接券商、不自动下单。

## 技术架构

- 后端：FastAPI、Pydantic、SQLite、LangGraph。
- 前端：Next.js、TypeScript。
- 研究内核：通过 `TradingAgentsGateway` 适配相邻 TradingAgents 仓库。
- 数据治理：所有判断引用 `EvidenceItem`，每次运行固定 `analysis_as_of`。
- 建议等级：`maintain`、`watch`、`research`、`rebalance_candidate`。

## 工作流

1. 日报：采集、新闻宏观、管理层原声、持仓关联、情报摘要。
2. 周报：组合与 IPS、异常筛选、地区和研究 Agents、风险委员会、CIO。
3. 个股研究：地区、基本面、财报、新闻与管理层、证据门禁、多空辩论、研究裁判、
   条件式风险委员会、CIO。

## 数据优先级

1. S1 法定披露和政府统计。
2. S2 管理层一手表达，标记为 `management_claim`。
3. S3 结构化行情与衍生数据。
4. S4 新闻，仅用于事件发现。
5. S5 社区情绪，仅作为低权重辅助。

正式公告优先于管理层问答。没有可验证数据时返回结构化 `NO_DATA`，不得由模型猜测。
历史运行只允许使用 `available_as_of` 不晚于截止时间的证据。

## 验收

- 后端测试、静态检查通过。
- 前端单测、Lint、构建和 Playwright E2E 通过。
- 未来信息泄漏为零。
- 关键结论可追溯到证据。
- Live 和 Demo 数据隔离。
- 无无条件交易指令，无密钥或真实持仓泄露。

