# WealthPilot 运行与修改手册

## 目录

```text
src/wealthpilot/
  agents/          Agent Registry
  domain/          Pydantic 合约与证据治理
  providers/       SEC、FRED、Tushare、yfinance、手工官方文档
  adapters/        TradingAgents Gateway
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
- `TRADINGAGENTS_PATH`: 相邻 TradingAgents 仓库路径。
- `SEC_USER_AGENT`: SEC 要求的应用与联系信息。
- `FRED_API_KEY`、`TUSHARE_TOKEN`、`ALPHA_VANTAGE_API_KEY`: 可选 Provider 密钥。
- `OPENAI_API_KEY`: 下一阶段启用 LLM 执行时使用；当前确定性骨架不会读取。
- `NEXT_PUBLIC_API_URL`: 前端 Live 状态管理的 API 地址。

## 启动

```bash
uv sync --extra dev --extra providers
uv run uvicorn wealthpilot.api:app --reload --port 8000
```

```bash
cd frontend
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
3. `POST /evidence/manual`
4. `POST /runs/daily-intelligence`、`/runs/weekly-review` 或
   `/runs/security-research`
5. `GET /runs/{run_id}` 与 `GET /evidence/{evidence_id}`
6. `POST /decisions`
7. `GET /reviews/{decision_id}`

完整请求体可直接在 `/docs` 中执行，也可参考 `tests/api/test_api.py`。

## 常见修改

- 调整某个 Agent：先查 `docs/AGENT_CATALOG.md`，按 `agent_id` 修改 Registry 和对应测试。
- 调整数据优先级：修改 `domain/evidence.py`，必须添加时间穿越或冲突测试。
- 新增数据源：遵循 `docs/DATA_SOURCES.md` 的 Provider 合约，不得静默 fallback。
- 新增 API：保持 Demo/Live store 由 `StoreFactory` 创建，不得在响应中返回密钥。
- 修改页面：维持暖白、石墨、单一靛蓝强调；优先表格、分栏、时间线和风险带。

## 当前限制

- Agent 尚未绑定生产 LLM 和专用提示词，目前输出确定性的证据状态、缺口和治理结论。
- TradingAgents Gateway 已支持健康检查与类加载，尚未启用其外部模型调用和生产检查点。
- A 股站点、IR 和互动平台当前依赖官方链接/原文导入，没有脆弱的页面抓取。
- 前端当前展示授权 Demo 数据；后端业务 API 已可用，Live 页面状态管理待下一阶段接入。
- 调度定义已完成，但需要实际部署进程提供回调并启动。
- 系统不计算税务、法规适当性，不替代持牌专业意见。
