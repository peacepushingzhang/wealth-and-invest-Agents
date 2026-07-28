from __future__ import annotations

import sys
import tomllib
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TradingAgentsHealth:
    available: bool
    version: str | None
    reason: str | None
    repository_path: str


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

