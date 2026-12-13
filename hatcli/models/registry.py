"""Registro e gerenciamento de modelos customizados."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, List

from .base import ModelConfig, CustomModel

MODELS_DIR = Path("models_custom")
RAG_DIR = Path("models_custom/rag")


class ModelRegistry:
    """Gerencia modelos customizados salvos em disco."""

    def __init__(self, models_dir: Path = MODELS_DIR, rag_dir: Path = RAG_DIR) -> None:
        self.models_dir = models_dir
        self.rag_dir = rag_dir
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.rag_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, CustomModel] = {}
        self._load_all()

    def _load_all(self) -> None:
        """Carrega todos os modelos salvos em memória."""
        self._cache.clear()
        if not self.models_dir.exists():
            return
        for arquivo in sorted(self.models_dir.glob("*.json")):
            try:
                config = ModelConfig.load_from_file(arquivo)
                self._cache[config.name] = CustomModel(config)
            except Exception as exc:  # pragma: no cover
                print(f"[hatcli] Aviso: falha ao carregar modelo '{arquivo.name}': {exc}")

    def register(self, config: ModelConfig) -> None:
        """Registra/salva um modelo."""
        config.updated_at = datetime_now()
        config.save_to_file(self.models_dir / f"{config.name}.json")
        self._cache[config.name] = CustomModel(config)

    def get(self, name: str) -> Optional[CustomModel]:
        """Retorna um modelo pelo nome."""
        return self._cache.get(name)

    def list(self) -> List[CustomModel]:
        """Lista todos os modelos."""
        return list(self._cache.values())

    def delete(self, name: str) -> bool:
        """Deleta um modelo."""
        arquivo = self.models_dir / f"{name}.json"
        if arquivo.exists():
            arquivo.unlink()
            self._cache.pop(name, None)
            return True
        return False

    def exists(self, name: str) -> bool:
        return name in self._cache


def datetime_now() -> str:
    from datetime import datetime

    return datetime.now().isoformat()


# Instância global
model_registry = ModelRegistry()
