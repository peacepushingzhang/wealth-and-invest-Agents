from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

AgentCategory = Literal["personal", "research", "debate", "risk", "governance"]
WorkflowName = Literal["daily_intelligence", "weekly_review", "security_research"]


@dataclass(frozen=True)
class AgentDefinition:
    agent_id: str
    display_name: str
    category: AgentCategory
    responsibility: str
    input_contract: str
    output_contract: str
    evidence_tiers: tuple[str, ...]
    markets: tuple[str, ...]
    default_workflows: tuple[WorkflowName, ...]
    activation_rule: str
    non_goals: tuple[str, ...]

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def _agent(
    agent_id: str,
    display_name: str,
    category: AgentCategory,
    responsibility: str,
    *,
    evidence_tiers: tuple[str, ...] = (),
    markets: tuple[str, ...] = (),
    workflows: tuple[WorkflowName, ...] = (),
    activation_rule: str = "由工作流显式启用",
    non_goals: tuple[str, ...] = ("不得生成无条件交易指令",),
    input_contract: str = "RunContext",
    output_contract: str = "AgentFinding",
) -> AgentDefinition:
    return AgentDefinition(
        agent_id=agent_id,
        display_name=display_name,
        category=category,
        responsibility=responsibility,
        input_contract=input_contract,
        output_contract=output_contract,
        evidence_tiers=evidence_tiers,
        markets=markets,
        default_workflows=workflows,
        activation_rule=activation_rule,
        non_goals=non_goals,
    )


_AGENTS = (
    _agent(
        "wealth_planner",
        "个人财富规划",
        "personal",
        "评估现金流、负债、备用金、目标期限和可投资资金边界。",
        workflows=("weekly_review",),
        non_goals=("不得选择具体证券", "不得生成无条件交易指令"),
    ),
    _agent(
        "investment_strategist",
        "投资策略",
        "personal",
        "维护 IPS、长期资产配置、再平衡带宽和组合约束。",
        workflows=("weekly_review",),
        non_goals=("不得绕过 IPS 约束", "不得生成无条件交易指令"),
    ),
    _agent(
        "cn_equity_analyst",
        "A 股研究",
        "research",
        "分析 A 股法定披露、监管问询、行业政策和制度风险。",
        evidence_tiers=("S1", "S2", "S3", "S4"),
        markets=("CN",),
        workflows=("weekly_review", "security_research"),
        activation_rule="组合或研究标的包含 A 股时启用",
        non_goals=("不得用聚合数据覆盖正式公告", "不得生成无条件交易指令"),
    ),
    _agent(
        "us_equity_analyst",
        "美股研究",
        "research",
        "分析 SEC 文件、公司 IR、美国宏观环境和制度信息。",
        evidence_tiers=("S1", "S2", "S3", "S4"),
        markets=("US",),
        workflows=("weekly_review", "security_research"),
        activation_rule="组合或研究标的包含美股时启用",
        non_goals=("不得用媒体数字覆盖 SEC 文件", "不得生成无条件交易指令"),
    ),
    _agent(
        "fundamentals_valuation",
        "基本面与估值",
        "research",
        "评估盈利质量、资产负债、现金流、历史估值和同业比较。",
        evidence_tiers=("S1", "S3"),
        workflows=("weekly_review", "security_research"),
        non_goals=("不得把衍生估值标记为原始事实", "不得生成无条件交易指令"),
    ),
    _agent(
        "earnings_interpreter",
        "财报解读",
        "research",
        "识别财报同比环比、预期差、指引、非经常项目和会计异常。",
        evidence_tiers=("S1", "S2", "S3"),
        workflows=("weekly_review", "security_research"),
        activation_rule="存在新财报、业绩预告或业绩会时启用",
        non_goals=("不得使用披露日晚于分析截止日的财报", "不得生成无条件交易指令"),
    ),
    _agent(
        "management_voice",
        "管理层原声",
        "research",
        "提炼公司 IR、互动平台和业绩会中的管理层主张及口径变化。",
        evidence_tiers=("S1", "S2"),
        workflows=("daily_intelligence", "security_research"),
        activation_rule="存在新增 IR、互动问答或业绩会材料时启用",
        non_goals=("不得把管理层主张标记为 verified_fact", "不得生成无条件交易指令"),
    ),
    _agent(
        "news_macro",
        "新闻与宏观",
        "research",
        "聚类公司事件、政府宏观和行业数据，并匹配组合持仓。",
        evidence_tiers=("S1", "S2", "S4"),
        workflows=("daily_intelligence", "weekly_review", "security_research"),
        non_goals=("不得按转载数量提高置信度", "不得生成无条件交易指令"),
    ),
    _agent(
        "market_technical",
        "市场与技术",
        "research",
        "计算趋势、波动率、流动性和异常成交，仅作辅助。",
        evidence_tiers=("S3",),
        workflows=("weekly_review", "security_research"),
        activation_rule="标的波动、成交或回撤触发规则阈值时启用",
        non_goals=("不得仅凭技术指标改变长期策略", "不得生成无条件交易指令"),
    ),
    _agent(
        "sentiment",
        "市场情绪",
        "research",
        "观察当前社区讨论强度和分歧度。",
        evidence_tiers=("S5",),
        activation_rule="用户主动要求或检测到异常热度时启用；历史运行禁用",
        non_goals=("不得用于历史截止日回测", "不得生成无条件交易指令"),
    ),
    _agent(
        "bull_researcher",
        "多头研究",
        "debate",
        "基于同一证据集构建支持投资论点。",
        evidence_tiers=("S1", "S2", "S3", "S4", "S5"),
        workflows=("security_research",),
        non_goals=("不得忽略反方证据", "不得生成无条件交易指令"),
    ),
    _agent(
        "bear_researcher",
        "空头研究",
        "debate",
        "基于同一证据集构建反对投资论点。",
        evidence_tiers=("S1", "S2", "S3", "S4", "S5"),
        workflows=("security_research",),
        non_goals=("不得虚构风险", "不得生成无条件交易指令"),
    ),
    _agent(
        "research_judge",
        "研究裁判",
        "debate",
        "比较多空证据强弱，识别分歧并形成证券层结论。",
        evidence_tiers=("S1", "S2", "S3", "S4", "S5"),
        workflows=("security_research",),
        output_contract="ResearchVerdict",
        non_goals=("不得隐藏数据缺口", "不得生成无条件交易指令"),
    ),
    _agent(
        "risk_aggressive",
        "激进风险委员",
        "risk",
        "从收益机会和风险承受上限角度评估组合影响。",
        evidence_tiers=("S1", "S2", "S3", "S4", "S5"),
        workflows=("weekly_review", "security_research"),
        non_goals=("不得绕过最大回撤约束", "不得生成无条件交易指令"),
    ),
    _agent(
        "risk_conservative",
        "保守风险委员",
        "risk",
        "从永久损失、流动性和极端情景角度评估组合。",
        evidence_tiers=("S1", "S2", "S3", "S4", "S5"),
        workflows=("weekly_review", "security_research"),
        non_goals=("不得把所有波动等同永久损失", "不得生成无条件交易指令"),
    ),
    _agent(
        "risk_neutral",
        "中性风险委员",
        "risk",
        "从基准配置、相关性和风险预算角度评估组合。",
        evidence_tiers=("S1", "S2", "S3", "S4", "S5"),
        workflows=("weekly_review", "security_research"),
        non_goals=("不得忽略 IPS 约束", "不得生成无条件交易指令"),
    ),
    _agent(
        "cio",
        "CIO 总控",
        "governance",
        "汇总个人、证券和组合结论，生成四级建议与复查条件。",
        evidence_tiers=("S1", "S2", "S3", "S4", "S5"),
        workflows=("weekly_review", "security_research"),
        output_contract="PortfolioRecommendation",
        non_goals=("不得输出 BUY/SELL/HOLD", "不得生成无条件交易指令"),
    ),
    _agent(
        "reviewer",
        "复盘与评估",
        "governance",
        "比较当时证据、用户决策和后续结果，沉淀过程经验。",
        evidence_tiers=("S1", "S2", "S3", "S4", "S5"),
        activation_rule="用户记录决策且存在后续观察窗口时启用",
        output_contract="ReviewOutcome",
        non_goals=("不得用结果倒推当时未知信息", "不得生成无条件交易指令"),
    ),
)

AGENT_REGISTRY: dict[str, AgentDefinition] = {agent.agent_id: agent for agent in _AGENTS}


def get_agent(agent_id: str) -> AgentDefinition:
    try:
        return AGENT_REGISTRY[agent_id]
    except KeyError as exc:
        raise KeyError(f"unknown agent: {agent_id}") from exc


def list_agents() -> list[AgentDefinition]:
    return list(AGENT_REGISTRY.values())
