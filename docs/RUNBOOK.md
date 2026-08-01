# WealthPilot 运行与修改手册

## 目录

```text
src/wealthpilot/
  agents/          Agent Registry
  domain/          Pydantic 合约与证据治理
  providers/       SEC、FRED、Tushare、yfinance、手工官方文档
  adapters/        TradingAgents Gateway
  integrations.py  模型运行时与 Provider 配置状态
  runtime.py       可替换的外部研究运行时合约
  graphs/          LangGraph 工作流
  api.py           FastAPI 路由
  storage.py       SQLite JSON 记录与 Demo/Live 隔离
  scheduler.py     上海时区调度定义
frontend/
  src/app/         七个业务页面
  src/components/  应用壳、证据检查器、运行阶段
  src/data/        授权演示数据和 Agent 页面数据
  e2e/             完整业务链路与移动端测试
```

## 环境

复制 `.env.example`，真实密钥只通过环境变量提供，不写入代码或日志。

- `WEALTHPILOT_MODE`: `demo` 或 `live`。
- `WEALTHPILOT_DATA_DIR`: 两种 SQLite 数据库的共同父目录。
- `WEALTHPILOT_CORS_ORIGINS`: 允许访问 API 的前端来源，逗号分隔。
- `WEALTHPILOT_AGENT_RUNTIME`: `deterministic`（默认）或 `tradingagents`。
- `WEALTHPILOT_TRADINGAGENTS_STATE_DIR`: TradingAgents 检查点、日志和记忆目录。
- `TRADINGAGENTS_PATH`: 相邻 TradingAgents 仓库路径。
- `TRADINGAGENTS_LLM_PROVIDER`、`TRADINGAGENTS_DEEP_THINK_LLM`、
  `TRADINGAGENTS_QUICK_THINK_LLM`: 模型提供商和模型名称。
- `TRADINGAGENTS_LLM_BACKEND_URL`: OpenAI-compatible 或本地模型端点，可选。
- `SEC_USER_AGENT`: SEC 要求的应用与联系信息。
- `FRED_API_KEY`、`TUSHARE_TOKEN`、`ALPHA_VANTAGE_API_KEY`: 可选 Provider 密钥。
- `OPENAI_API_KEY` 等模型密钥：仅在对应模型提供商启用时由 TradingAgents 读取。
- `NEXT_PUBLIC_WEALTHPILOT_API_URL`: 前端 API 地址。

## 启动

```bash
cp .env.example .env
set -a
source .env
set +a
uv sync --extra dev --extra providers
uv run uvicorn wealthpilot.api:app --reload --port 8000
```

```bash
cd frontend
cp .env.example .env.local
pnpm install
pnpm dev
```

调度器由部署入口注册回调后启动：

```python
from wealthpilot.scheduler import build_scheduler

scheduler = build_scheduler(run_named_workflow)
scheduler.start()
```

不要在模块导入时自动启动，以免多进程部署重复调度。

## API 主链路

1. `POST /profiles/ips`
2. `POST /portfolio/import` 或 `POST /portfolio/import/csv`
3. `POST /evidence/manual`，或在 Live 模式调用
   `POST /providers/{sec_edgar|fred|tushare|yfinance}/fetch`
4. `POST /runs/daily-intelligence`、`/runs/weekly-review` 或
   `/runs/security-research`
5. `GET /runs/{run_id}` 与 `GET /evidence/{evidence_id}`
6. `POST /decisions`
7. `GET /reviews/{decision_id}`

配置状态使用 `GET /integrations/status`。它只检查本地仓库、可选依赖与环境变量是否存在，
不会在页面加载时探测外网，也不会返回密钥内容。

## TradingAgents 运行边界

- `deterministic` 是安全默认值，三类工作流均可离线执行。
- `tradingagents` 只增强个股研究；财富规划、组合策略、证据门禁和最终建议约束仍由
  WealthPilot 负责。
- 只有截止日前存在合格证据时才调用外部模型。
- TradingAgents 的 market/news/fundamentals、辩论和风险意见映射回对应
  `AgentFinding`；最终 CIO 建议仍由 WealthPilot 生成。已知无条件交易措辞会在映射时移除，
  模型输出不能绕过证据 ID 和建议约束。
- 配置错误或调用失败会写入 `RunRecord.error_messages` 并将运行标记为 `degraded`。

完整请求体可直接在 `/docs` 中执行，也可参考 `tests/api/test_api.py`。

## 常见修改

- 调整某个 Agent：先查 `docs/AGENT_CATALOG.md`，按 `agent_id` 修改 Registry 和对应测试。
- 调整数据优先级：修改 `domain/evidence.py`，必须添加时间穿越或冲突测试。
- 新增数据源：遵循 `docs/DATA_SOURCES.md` 的 Provider 合约，不得静默 fallback。
- 新增 API：保持 Demo/Live store 由 `StoreFactory` 创建，不得在响应中返回密钥。
- 修改页面：维持暖白、石墨、单一靛蓝强调；优先表格、分栏、时间线和风险带。

## 当前限制

- TradingAgents 已可选执行，但实际效果、成本和速度取决于用户配置的模型及上游数据源；
  默认测试不会访问外部模型。
- A 股站点、IR 和互动平台当前依赖官方链接/原文导入，没有脆弱的页面抓取。
- 新闻与社区情绪尚未接生产连接器。
- 调度定义已完成，但需要实际部署进程提供回调并启动。
- 系统不计算税务、法规适当性，不替代持牌专业意见。
