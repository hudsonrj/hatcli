"""Registro de modelos customizados.

Lê os modelos que vêm no pacote e os do usuário (~/.hatcli/models), que têm
prioridade. Tudo o que é gravado vai para a pasta do usuário.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .. import paths
from .base import CustomModel, ModelConfig


def check_name(name: str) -> str:
    if not re.fullmatch(r"[\w][\w.-]{0,63}", name or ""):
        raise ValueError(f"Nome de modelo inválido: {name!r} (use letras, números, '-', '_' ou '.')")
    return name


class ModelRegistry:
    def _dirs(self) -> list[Path]:
        return [paths.BUNDLED_MODELS, paths.models_dir()]

    def _load(self) -> dict[str, CustomModel]:
        found: dict[str, CustomModel] = {}
        for folder in self._dirs():
            for file in sorted(folder.glob("*.json")):
                try:
                    config = ModelConfig.load_from_file(file)
                except Exception as exc:
                    print(f"[hatcli] Aviso: modelo ignorado '{file.name}': {exc}")
                    continue
                found[config.name] = CustomModel(config)
        from .. import org  # especialistas da empresa (empresa › área › assunto)

        for config in org.models():
            found.setdefault(config.name, CustomModel(config))
        return found

    def register(self, config: ModelConfig) -> None:
        check_name(config.name)
        config.updated_at = datetime.now().isoformat()
        config.save_to_file(paths.models_dir() / f"{config.name}.json")

    def get(self, name: str) -> Optional[CustomModel]:
        found = self._load()
        if name in found:
            return found[name]
        from .. import org

        alias = org.resolve(name)  # "financeiro/conciliacao" ou só "conciliacao"
        return found.get(alias) if alias else None

    def list(self) -> List[CustomModel]:
        return list(self._load().values())

    def exists(self, name: str) -> bool:
        return self.get(name) is not None

    def is_org(self, name: str) -> bool:
        from .. import org

        return any(c.name == name for c in org.models())

    def is_bundled(self, name: str) -> bool:
        return not (paths.models_dir() / f"{name}.json").exists() and (
            paths.BUNDLED_MODELS / f"{name}.json"
        ).exists()

    def delete(self, name: str) -> bool:
        """Apaga apenas modelos do usuário (os da organização são arquivos da pasta da empresa)."""
        file = paths.models_dir() / f"{check_name(name)}.json"
        if not file.exists():
            return False
        file.unlink()
        (paths.models_dir() / "rag" / f"{name}.json").unlink(missing_ok=True)
        return True


model_registry = ModelRegistry()
