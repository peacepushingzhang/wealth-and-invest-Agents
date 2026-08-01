from __future__ import annotations

import importlib.util
import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from wealthpilot.adapters.tradingagents import (
    TradingAgentsGateway,
    TradingAgentsSettings,
)
from wealthpilot.runtime import ExternalResearchResult


class RuntimeStatus(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    runtime_id: str
    configured: bool
    available: bool
    ready: bool
    detail: str
    version: str | None = None


class ProviderStatus(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    provider_id: str
    tier: str
    configured: bool
    available: bool
    detail: str


class IntegrationStatus(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    runtime: RuntimeStatus
    providers: list[ProviderStatus]


def _configured(name: str) -> bool:
    return bool(os.getenv(name, "").strip())


def tradingagents_settings(data_dir: Path) -> TradingAgentsSettings:
    return TradingAgentsSettings(
        llm_provider=os.getenv("TRADINGAGENTS_LLM_PROVIDER", "openai").strip(),
        deep_think_llm=os.getenv("TRADINGAGENTS_DEEP_THINK_LLM", "gpt-5.5").strip(),
        quick_think_llm=os.getenv("TRADINGAGENTS_QUICK_THINK_LLM", "gpt-5.4-mini").strip(),
        backend_url=os.getenv("TRADINGAGENTS_LLM_BACKEND_URL") or None,
        output_language=os.getenv("TRADINGAGENTS_OUTPUT_LANGUAGE", "Chinese").strip(),
        max_debate_rounds=int(os.getenv("TRADINGAGENTS_MAX_DEBATE_ROUNDS", "1")),
        max_risk_discuss_rounds=int(os.getenv("TRADINGAGENTS_MAX_RISK_ROUNDS", "1")),
        checkpoint_enabled=os.getenv("TRADINGAGENTS_CHECKPOINT_ENABLED", "true").lower()
        in {"true", "1", "yes", "on"},
        state_dir=Path(
            os.getenv(
                "WEALTHPILOT_TRADINGAGENTS_STATE_DIR",
                str(data_dir / "tradingagents"),
            )
        ),
    )


def _provider_auth_ready(provider: str) -> bool:
    secrets = {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "google": "GOOGLE_API_KEY",
        "azure": "AZURE_OPENAI_API_KEY",
        "xai": "XAI_API_KEY",
        "deepseek": "DEEPSEEK_API_KEY",
        "openrouter": "OPENROUTER_API_KEY",
        "qwen": "DASHSCOPE_API_KEY",
        "qwen-cn": "DASHSCOPE_CN_API_KEY",
        "glm": "ZHIPU_API_KEY",
        "glm-cn": "ZHIPU_CN_API_KEY",
        "minimax": "MINIMAX_API_KEY",
        "minimax-cn": "MINIMAX_CN_API_KEY",
        "mistral": "MISTRAL_API_KEY",
        "kimi": "MOONSHOT_API_KEY",
        "groq": "GROQ_API_KEY",
        "nvidia": "NVIDIA_API_KEY",
    }
    if provider == "openai_compatible":
        return _configured("TRADINGAGENTS_LLM_BACKEND_URL")
    if provider == "bedrock":
        return _configured("AWS_PROFILE") or _configured("AWS_ACCESS_KEY_ID")
    if provider == "ollama":
        return True
    key = secrets.get(provider)
    return _configured(key) if key else False


def runtime_status(data_dir: Path) -> RuntimeStatus:
    runtime_id = os.getenv("WEALTHPILOT_AGENT_RUNTIME", "deterministic").strip().lower()
    if runtime_id == "deterministic":
        return RuntimeStatus(
            runtime_id=runtime_id,
            configured=True,
            available=True,
            ready=True,
            detail="evidence_governed_deterministic",
        )
    if runtime_id != "tradingagents":
        return RuntimeStatus(
            runtime_id=runtime_id,
            configured=False,
            available=False,
            ready=False,
            detail="unsupported_runtime",
        )
    repository = Path(os.getenv("TRADINGAGENTS_PATH", "../TradingAgents"))
    gateway_health = TradingAgentsGateway(repository).health()
    settings = tradingagents_settings(data_dir)
    configured = bool(
        settings.llm_provider
        and settings.deep_think_llm
        and settings.quick_think_llm
        and _provider_auth_ready(settings.llm_provider)
    )
    detail = gateway_health.reason or ("ready" if configured else "provider_not_configured")
    return RuntimeStatus(
        runtime_id=runtime_id,
        configured=configured,
        available=gateway_health.available,
        ready=configured and gateway_health.available,
        detail=detail,
        version=gateway_health.version,
    )


def integration_status(data_dir: Path) -> IntegrationStatus:
    yfinance_available = importlib.util.find_spec("yfinance") is not None
    tushare_available = importlib.util.find_spec("tushare") is not None
    providers = [
        ProviderStatus(
            provider_id="manual_official",
            tier="S1/S2",
            configured=True,
            available=True,
            detail="official_link_or_document_import",
        ),
        ProviderStatus(
            provider_id="sec_edgar",
            tier="S1",
            configured=_configured("SEC_USER_AGENT"),
            available=True,
            detail="SEC_USER_AGENT",
        ),
        ProviderStatus(
            provider_id="fred",
            tier="S1",
            configured=_configured("FRED_API_KEY"),
            available=True,
            detail="FRED_API_KEY",
        ),
        ProviderStatus(
            provider_id="tushare",
            tier="S3",
            configured=_configured("TUSHARE_TOKEN"),
            available=tushare_available,
            detail="TUSHARE_TOKEN",
        ),
        ProviderStatus(
            provider_id="yfinance",
            tier="S3",
            configured=True,
            available=yfinance_available,
            detail="keyless_optional_dependency",
        ),
    ]
    return IntegrationStatus(runtime=runtime_status(data_dir), providers=providers)


class TradingAgentsRuntime:
    def __init__(self, *, gateway: TradingAgentsGateway, settings: TradingAgentsSettings) -> None:
        self._gateway = gateway
        self._settings = settings

    def execute(self, context: object, evidence: list[object]) -> ExternalResearchResult:
        target = getattr(context, "target", None)
        analysis_as_of = getattr(context, "analysis_as_of", None)
        include_sentiment = bool(getattr(context, "include_sentiment", False))
        if not target or analysis_as_of is None:
            raise ValueError("security context is incomplete")
        result = self._gateway.run_security_research(
            target=target,
            trade_date=analysis_as_of.date(),
            include_sentiment=include_sentiment,
            settings=self._settings,
        )
        return ExternalResearchResult(summaries=result.sections)


class UnavailableExternalRuntime:
    def __init__(self, detail: str) -> None:
        self._detail = detail

    def execute(self, context: object, evidence: list[object]) -> ExternalResearchResult:
        raise RuntimeError(f"configured runtime is not ready: {self._detail}")


def build_external_runtime(
    data_dir: Path,
) -> TradingAgentsRuntime | UnavailableExternalRuntime | None:
    status = runtime_status(data_dir)
    if status.runtime_id == "deterministic":
        return None
    if not status.ready:
        return UnavailableExternalRuntime(status.detail)
    repository = Path(os.getenv("TRADINGAGENTS_PATH", "../TradingAgents"))
    return TradingAgentsRuntime(
        gateway=TradingAgentsGateway(repository),
        settings=tradingagents_settings(data_dir),
    )
