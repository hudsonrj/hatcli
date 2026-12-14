"""Skills da hatcli. Importar este pacote registra todas as nativas."""

from .base import Skill, SkillResult
from .registry import SkillRegistry, skill_registry

from . import builtin  # noqa: F401,E402
from . import git_skills  # noqa: F401,E402
from . import fundskills  # noqa: F401,E402
from . import superpowers  # noqa: F401,E402
from . import skill_creator  # noqa: F401,E402
from . import pdi_energia_skills  # noqa: F401,E402

__all__ = ["Skill", "SkillResult", "SkillRegistry", "skill_registry"]
