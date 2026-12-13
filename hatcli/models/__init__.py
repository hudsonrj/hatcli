"""Sistema de Modelos Customizados da hatcli.

Permite criar modelos especializados combinando:
- Modelo base (qualquer um disponível na API)
- System prompt especializado (personalidade/especialidade)
- Arquivos de contexto carregados (documentação, código de referência)
- Skills específicas habilitadas
- Regras de comportamento
"""

from .base import CustomModel, ModelConfig
from .registry import ModelRegistry, model_registry

__all__ = ["CustomModel", "ModelConfig", "ModelRegistry", "model_registry"]
