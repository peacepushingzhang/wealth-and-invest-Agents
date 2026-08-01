# WealthPilot

WealthPilot 是一个本地优先、证据可追溯的个人投资 Multi-Agent 决策支持 MVP，覆盖
A 股、美股与 ETF。系统提供每日情报、每周组合体检、个股研究、决策记录和复盘，
但不连接券商、不自动下单，也不输出无条件买卖指令。

## 当前可执行能力

- 18 个稳定 `agent_id`，统一登记输入、输出、证据权限、启用条件和非职责范围。
- 日报、周报、个股研究三个 LangGraph 工作流，Agent 失败时保留其他结果并降级。
- `analysis_as_of` 时间门禁、S1–S5 来源分级、正式披露优先、结构化 `NO_DATA`。
- SEC、FRED、Tushare、yfinance 与官方文档导入适配器；内容哈希去重。
- FastAPI、SQLite、Live/Demo 物理隔离、CSV 持仓导入、Provider 拉取、决策与复盘接口。
- Next.js 机构研究工作台，所有业务页读取 Live API，支持桌面与移动端证据检查。
- 每日 07:30、周日 20:00（Asia/Shanghai）的调度定义。

默认 Agent 执行为确定性证据治理骨架，便于测试和审计；设置
`WEALTHPILOT_AGENT_RUNTIME=tradingagents` 后，个股研究可调用相邻 TradingAgents 的完整
研究图。真实模型运行仍需仓库、模型和合格证据同时就绪，失败会显式降级，原仓库保持不变。

## 本地启动

要求 Python 3.11+、uv、Node.js 20+ 和 pnpm。

```bash
cp .env.example .env
set -a
source .env
set +a
uv sync --extra dev --extra providers
uv run uvicorn wealthpilot.api:app --reload --port 8000
```

另开终端：

```bash
cd frontend
cp .env.example .env.local
pnpm install
pnpm dev
```

访问：

- 前端：[http://127.0.0.1:3000](http://127.0.0.1:3000)
- API 文档：[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

默认使用 `data/demo/wealthpilot.sqlite3`。要使用 Live 数据库，将
`WEALTHPILOT_MODE=live`；两种模式不会交叉读取。

启用 TradingAgents 前，在 `.env` 中配置运行时、模型提供商和对应密钥。状态可在前端
“数据源设置”或 `GET /integrations/status` 查看；接口只返回布尔状态，不返回密钥值。

## 验证

```bash
uv run pytest
uv run ruff check .
cd frontend
pnpm test
pnpm lint
pnpm build
pnpm exec playwright test
```

Playwright 会启动隔离的 Demo API 与前端测试服务器，完整验证持仓导入、周报、证据、
决策和复盘链路。

## 文档

- [执行方案](docs/IMPLEMENTATION_PLAN.md)
- [Agent 职责目录](docs/AGENT_CATALOG.md)
- [数据源与降级策略](docs/DATA_SOURCES.md)
- [运行与修改手册](docs/RUNBOOK.md)
- [测试先行任务清单](docs/superpowers/plans/2026-07-29-wealthpilot-mvp.md)
