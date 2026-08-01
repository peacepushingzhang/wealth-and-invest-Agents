# 数据源与降级策略

## 来源等级

| 等级 | 用途 | 当前 MVP |
|---|---|---|
| S1 | 法定披露、交易所文件、政府原始统计 | SEC、FRED、通用官方文档导入已实现 |
| S2 | 公司 IR、互动平台、业绩会管理层原声 | 通过官方链接与原文导入，标记 `management_claim` |
| S3 | 行情、估值和结构化衍生数据 | Tushare、yfinance 已实现；CSV 作为持仓兜底 |
| S4 | 新闻与媒体 | Registry 和权限已预留，Live 连接器待实现 |
| S5 | Reddit、StockTwits 等社区情绪 | 默认关闭，Live 连接器待实现 |

## Provider 状态

| Provider | 状态 | 关键行为 |
|---|---|---|
| `manual_official` | 可用 | 导入官方原文与链接，SHA-256 去重，支持 S1/S2 |
| `sec_edgar` | 可用 | 读取 SEC submissions，要求合规 User-Agent |
| `fred` | 可用 | 使用 `analysis_as_of` 日期设置 ALFRED 实时版本窗口 |
| `tushare` | 可用 | 缺少 Token 时返回可重试 `NO_DATA` |
| `yfinance` | 可用 | 超过允许时效的数据返回 `stale_data` |
| 巨潮/上交所/深交所 | 手工导入 | 不使用未经验证的私有接口；导入官方链接与原文 |
| 公司 IR/e互动/互动易/全景网 | 手工导入 | 一律作为管理层主张，不能覆盖正式公告 |
| 国家统计局/人民银行/海关/工信部/能源局 | 手工导入 | 官方文档进入 S1；专用 Provider 待扩展 |
| Alpha Vantage/理杏仁 | 未接入 | 可作为 S3 显式备选，不允许静默降级 |
| 新闻/社区 | 未接入 | 只作事件发现或低权重辅助 |

Live 模式通过 `POST /providers/{provider_id}/fetch` 执行上述自动 Provider，并将成功结果
按内容哈希写入证据库。Demo 模式返回 403，防止未经授权的实时数据进入演示库。配置状态
由 `GET /integrations/status` 提供；该接口不进行外网探测。

## 治理规则

1. `available_as_of > analysis_as_of` 的证据必须排除。
2. 相同 `conflict_key` 下，正式 S1 披露优先于 S2 管理层主张。
3. `rebalance_candidate` 必须具有 S1 支撑证据。
4. Provider 失败返回结构化 `NO_DATA`；只有调用方明确允许时才走配置的 fallback。
5. 同一 `content_hash` 只保存一次，防止重复转载虚增证据数量。
6. Demo 只接受合成或明确授权数据；Live 与 Demo 使用不同 SQLite 文件。

## 新增 Provider

实现 `EvidenceProvider.fetch(ProviderRequest) -> ProviderSuccess | NoData`，并至少测试：

- 正常返回；
- 限流；
- 无数据；
- 过期数据；
- 鉴权失败；
- 显式 fallback。

代码放在 `src/wealthpilot/providers/`，合约测试放在 `tests/providers/`。不要在失败时返回
空的“成功”结果，也不要把 S4/S5 提升为 S1。
