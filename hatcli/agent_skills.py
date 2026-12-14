"""Skills no padrão aberto SKILL.md (agentskills.io), com carregamento sob demanda.

Só nome e descrição vão para o prompt; o corpo é lido quando a skill é usada.
`allowed-tools` é ignorado de propósito: skill importada não se autoaprova.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import paths

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
MAX_SIZE = 20_000_000


@dataclass
class AgentSkill:
    name: str
    description: str
    folder: Path
    origin: str

    def body(self) -> str:
        return _split((self.folder / "SKILL.md").read_text(encoding="utf-8", errors="replace"))[1]

    def files(self) -> list[str]:
        return sorted(
            str(p.relative_to(self.folder)) for p in self.folder.rglob("*")
            if p.is_file() and p.name != "SKILL.md" and ".git" not in p.parts
        )[:50]


def _split(text: str) -> tuple[dict, str]:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", text, re.S)
    if not match:
        return {}, text
    try:
        meta = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return {}, match.group(2)
    return (meta if isinstance(meta, dict) else {}), match.group(2)


def _read(folder: Path, origin: str) -> AgentSkill | None:
    try:
        meta, _ = _split((folder / "SKILL.md").read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return None
    name, description = str(meta.get("name") or ""), str(meta.get("description") or "")
    if not NAME.fullmatch(name) or len(name) > 64 or not description.strip():
        return None
    return AgentSkill(name, " ".join(description.split())[:1024], folder, origin)


def roots() -> list[tuple[str, Path]]:
    found = [("hatcli", paths.home() / "skills")]
    if paths.is_trusted():
        found += [("projeto", Path.cwd() / ".hatcli" / "skills"),
                  ("projeto", Path.cwd() / ".claude" / "skills")]
    if os.getenv("HATCLI_CLAUDE_SKILLS", "1") != "0":
        found.append(("claude", Path.home() / ".claude" / "skills"))
    return found


def discover() -> dict[str, AgentSkill]:
    skills: dict[str, AgentSkill] = {}
    for origin, root in roots():
        if root.is_dir():
            for folder in sorted(root.iterdir()):
                if folder.is_dir() and (skill := _read(folder, origin)):
                    skills.setdefault(skill.name, skill)
    return skills


def catalog(limit: int = 40) -> str:
    skills = list(discover().values())[:limit]
    if not skills:
        return ""
    rows = "\n".join(f"- {s.name}: {s.description[:200]}" for s in skills)
    return f"Skills instaladas (carregue com use_skill quando a tarefa combinar):\n{rows}"


def load(name: str, file: str = "") -> str:
    skill = discover().get(name)
    if not skill:
        return f"ERRO: skill não encontrada: {name}"
    if file:
        target = (skill.folder / file).resolve()
        if not target.is_relative_to(skill.folder.resolve()) or not target.is_file():
            return f"ERRO: arquivo inexistente na skill: {file}"
        return target.read_text(encoding="utf-8", errors="replace")[:30000]
    extra = "\n".join(skill.files())
    return (f"# Skill {skill.name}\nPasta: {skill.folder}\n\n{skill.body()[:30000]}"
            + (f"\n\nArquivos da skill:\n{extra}" if extra else ""))


def _fetch(source: str, into: Path) -> Path:
    """Devolve a pasta local com o conteúdo de `source` (pasta, git ou URL do GitHub)."""
    local = Path(source).expanduser()
    if local.is_dir():
        return local
    match = re.fullmatch(r"(https://github\.com/[\w.-]+/[\w.-]+?)(?:\.git)?(?:/tree/([\w.-]+)(?:/(.*?))?)?/?", source)
    if match:
        url, branch, sub = match.groups()
    elif re.fullmatch(r"(https://|git@|file://)\S+", source):
        url, branch, sub = source, None, None
    else:
        raise ValueError(f"origem inválida: {source} (use uma pasta ou URL git/GitHub)")
    args = ["git", "clone", "--quiet", "--depth", "1", *(["--branch", branch] if branch else []),
            "--", url, str(into / "repo")]
    result = subprocess.run(args, capture_output=True, text=True, timeout=180,
                            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if result.returncode != 0:
        raise ValueError(f"não consegui baixar: {result.stderr.strip()[-300:]}")
    folder = (into / "repo" / (sub or "")).resolve()
    if not folder.is_relative_to((into / "repo").resolve()) or not folder.is_dir():
        raise ValueError(f"caminho não encontrado no repositório: {sub}")
    return folder


def install(source: str, force: bool = False) -> tuple[list[str], list[str]]:
    """Importa todas as skills encontradas; devolve (importadas, ignoradas)."""
    done: list[str] = []
    skipped: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        base = _fetch(source, Path(tmp))
        candidates = [base] if (base / "SKILL.md").is_file() else sorted(
            p.parent for p in base.rglob("SKILL.md") if ".git" not in p.parts
        )
        for folder in candidates:
            skill = _read(folder, "import")
            if not skill:
                skipped.append(f"{folder.name}: SKILL.md sem name/description válidos")
                continue
            files = [p for p in folder.rglob("*") if ".git" not in p.parts]
            if any(p.is_symlink() for p in files):
                skipped.append(f"{skill.name}: contém links simbólicos")
                continue
            if sum(p.stat().st_size for p in files if p.is_file()) > MAX_SIZE:
                skipped.append(f"{skill.name}: maior que 20 MB")
                continue
            target = paths.home() / "skills" / skill.name
            if target.exists():
                if not force:
                    skipped.append(f"{skill.name}: já instalada (use --force)")
                    continue
                shutil.rmtree(target)
            shutil.copytree(folder, target, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            done.append(skill.name)
    if not done and not skipped:
        skipped.append("nenhum SKILL.md encontrado")
    return done, skipped


def remove(name: str) -> bool:
    target = paths.home() / "skills" / name
    if not NAME.fullmatch(name) or not (target / "SKILL.md").is_file():
        return False
    shutil.rmtree(target)
    return True
