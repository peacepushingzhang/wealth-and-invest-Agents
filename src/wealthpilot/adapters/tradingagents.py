from __future__ import annotations

import re
import sys
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from importlib import import_module
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TradingAgentsHealth:
    available: bool
    version: str | None
    reason: str | None
    repository_path: str


@dataclass(frozen=True)
class TradingAgentsSettings:
    llm_provider: str
    deep_think_llm: str
    quick_think_llm: str
    state_dir: Path
    backend_url: str | None = None
    output_language: str = "Chinese"
    max_debate_rounds: int = 1
    max_risk_discuss_rounds: int = 1
    checkpoint_enabled: bool = True


@dataclass(frozen=True)
class TradingAgentsResearch:
    sections: dict[str, str]
    decision: Any


class TradingAgentsGateway:
    def __init__(self, repository_path: Path | str) -> None:
        self._repository_path = Path(repository_path).expanduser().resolve()

    def health(self) -> TradingAgentsHealth:
        package = self._repository_path / "tradingagents" / "__init__.py"
        pyproject = self._repository_path / "pyproject.toml"
        if not self._repository_path.is_dir() or not package.exists() or not pyproject.exists():
            return TradingAgentsHealth(
                available=False,
                version=None,
                reason="repository_not_found",
                repository_path=str(self._repository_path),
            )
        try:
            metadata = tomllib.loads(pyproject.read_text(encoding="utf-8"))
            version = str(metadata["project"]["version"])
        except (OSError, KeyError, tomllib.TOMLDecodeError):
            return TradingAgentsHealth(
                available=False,
                version=None,
                reason="invalid_pyproject",
                repository_path=str(self._repository_path),
            )
        return TradingAgentsHealth(
            available=True,
            version=version,
            reason=None,
            repository_path=str(self._repository_path),
        )

    def load_graph_class(self) -> type[Any]:
        health = self.health()
        if not health.available:
            raise RuntimeError(f"TradingAgents unavailable: {health.reason}")
        repository = str(self._repository_path)
        if repository not in sys.path:
            sys.path.insert(0, repository)
        module = import_module("tradingagents.graph.trading_graph")
        return module.TradingAgentsGraph

    def load_default_config(self) -> dict[str, Any]:
        health = self.health()
        if not health.available:
            raise RuntimeError(f"TradingAgents unavailable: {health.reason}")
        repository = str(self._repository_path)
        if repository not in sys.path:
            sys.path.insert(0, repository)
        module = import_module("tradingagents.default_config")
        return dict(module.DEFAULT_CONFIG)

    def run_security_research(
        self,
        *,
        target: str,
        trade_date: date,
        include_sentiment: bool,
        settings: TradingAgentsSettings,
        graph_class: type[Any] | None = None,
        default_config: Mapping[str, Any] | None = None,
    ) -> TradingAgentsResearch:
        health = self.health()
        if not health.available:
            raise RuntimeError(f"TradingAgents unavailable: {health.reason}")

        state_dir = settings.state_dir.expanduser().resolve()
        config = dict(default_config) if default_config is not None else self.load_default_config()
        config.update(
            {
                "llm_provider": settings.llm_provider,
                "deep_think_llm": settings.deep_think_llm,
                "quick_think_llm": settings.quick_think_llm,
                "backend_url": settings.backend_url,
                "output_language": settings.output_language,
                "max_debate_rounds": settings.max_debate_rounds,
                "max_risk_discuss_rounds": settings.max_risk_discuss_rounds,
                "checkpoint_enabled": settings.checkpoint_enabled,
                "results_dir": str(state_dir / "results"),
                "data_cache_dir": str(state_dir / "cache"),
                "memory_log_path": str(state_dir / "memory" / "trading_memory.md"),
            }
        )
        selected_analysts = ["market", "news", "fundamentals"]
        if include_sentiment:
            selected_analysts.append("social")
        graph_type = graph_class or self.load_graph_class()
        graph = graph_type(
            selected_analysts=tuple(selected_analysts),
            debug=False,
            config=config,
        )
        final_state, decision = graph.propagate(target, trade_date.isoformat())
        return TradingAgentsResearch(
            sections=self._extract_sections(final_state),
            decision=decision,
        )

    @staticmethod
    def _extract_sections(final_state: Mapping[str, Any]) -> dict[str, str]:
        debate = final_state.get("investment_debate_state") or {}
        risk = final_state.get("risk_debate_state") or {}
        candidates = {
            "market_technical": final_state.get("market_report"),
            "sentiment": final_state.get("sentiment_report"),
            "news_macro": final_state.get("news_report"),
            "fundamentals_valuation": final_state.get("fundamentals_report"),
            "bull_researcher": debate.get("bull_history"),
            "bear_researcher": debate.get("bear_history"),
            "research_judge": debate.get("judge_decision"),
            "risk_aggressive": risk.get("aggressive_history"),
            "risk_conservative": risk.get("conservative_history"),
            "risk_neutral": risk.get("neutral_history"),
        }
        return {
            agent_id: TradingAgentsGateway._sanitize_research_text(str(content))
            for agent_id, content in candidates.items()
            if content is not None and str(content).strip()
        }

    @staticmethod
    def _sanitize_research_text(content: str) -> str:
        sanitized = content.strip()
        for phrase in ("立即买入", "立即卖出", "全仓", "清仓"):
            sanitized = sanitized.replace(phrase, "[已移除无条件交易措辞]")
        sanitized = re.sub(
            r"(?i)\b(?:buy\s+now|sell\s+now|all\s+in)\b",
            "[direction removed]",
            sanitized,
        )
        return sanitized[:6000]
