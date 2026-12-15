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
    profiles: tuple = ()  # perfis para os quais a receita é listada (vazio: todos)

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
    raw = meta.get("perfil") or []
    perfis = tuple(p.strip().lower() for p in (raw.split(",") if isinstance(raw, str) else raw) if str(p).strip())
    return AgentSkill(name, " ".join(description.split())[:1024], folder, origin, perfis)


def roots() -> list[tuple[str, Path]]:
    found = [("hatcli", paths.home() / "skills")]
    if paths.is_trusted():
        found += [("projeto", Path.cwd() / ".hatcli" / "skills"),
                  ("projeto", Path.cwd() / ".claude" / "skills")]
    if os.getenv("HATCLI_CLAUDE_SKILLS", "1") != "0":
        found.append(("claude", Path.home() / ".claude" / "skills"))
    found.append(("receita", paths.BUNDLED_RECIPES))  # as suas e as do projeto vêm antes
    if os.getenv("HATCLI_ECC", "1") != "0":
        found.append(("ecc", paths.BUNDLED_ECC / "skills"))  # por último: as suas sempre ganham
    return found


_BUNDLED: dict[str, dict[str, "AgentSkill"]] = {}  # o pacote não muda: lê uma vez só


def _scan(origin: str, root: Path) -> dict[str, "AgentSkill"]:
    found: dict[str, AgentSkill] = {}
    if root.is_dir():
        for folder in sorted(root.iterdir()):
            if folder.is_dir() and (skill := _read(folder, origin)):
                found.setdefault(skill.name, skill)
    return found


def discover() -> dict[str, AgentSkill]:
    skills: dict[str, AgentSkill] = {}
    for origin, root in roots():
        if origin in ("ecc", "receita"):
            if str(root) not in _BUNDLED:
                _BUNDLED[str(root)] = _scan(origin, root)
            found = _BUNDLED[str(root)]
        else:
            found = _scan(origin, root)
        for name, skill in found.items():
            skills.setdefault(name, skill)
    return skills


CATALOG_LIMIT = 40


def recipes(profile: str = "") -> list["AgentSkill"]:
    """Receitas de trabalho; com perfil, só as indicadas para ele."""
    found = [s for s in discover().values() if s.origin == "receita"]
    return [s for s in found if not profile or not s.profiles or profile in s.profiles]


def recipes_text(profile: str = "") -> str:
    mine, others = recipes(profile), [s for s in recipes() if s not in recipes(profile)]
    rows = "\n".join(f"- **{s.name}** — {s.description}" for s in mine)
    more = ("\n\nOutras receitas (de outros perfis): " + ", ".join(s.name for s in others)) if others else ""
    head = f"Receitas para o perfil **{profile}**" if profile and profile != "dev" else "Receitas disponíveis"
    return (f"{head} (peça em linguagem normal, ex.: \"faça uma ata com estas anotações\"; o assistente usa a receita):\n\n"
            f"{rows}{more}")


def catalog(limit: int = CATALOG_LIMIT, profile: str = "") -> str:
    """Poucas skills: lista tudo. Muitas (ECC): só as suas e as receitas do perfil + aviso para buscar com find_skills."""
    skills = list(discover().values())
    if not skills:
        return ""
    listed_recipes = set(s.name for s in recipes(profile)) if profile and profile != "dev" else set()
    mine = [s for s in skills if s.origin not in ("ecc", "receita") or s.name in listed_recipes][:limit]
    bundled = sum(1 for s in skills if s.origin in ("ecc", "receita") and s.name not in listed_recipes)
    rows = "\n".join(f"- {s.name}: {s.description[:200]}" for s in mine)
    if not bundled:
        return f"Skills instaladas (carregue com use_skill quando a tarefa combinar):\n{rows}"
    head = (f"Há {bundled} skills prontas (receitas de trabalho como ata, status e riscos; arquitetura, testes, segurança, "
            "linguagens, frameworks…). "
            "Para uma tarefa especializada, busque com find_skills(query) e carregue com use_skill(name).")
    return head + (f"\nSkills suas (use_skill):\n{rows}" if rows else "")


def search(query: str, limit: int = 8) -> str:
    words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 2]
    if not words:
        return "Informe palavras-chave, por exemplo: 'testes python' ou 'segurança api'."
    scored = []
    for skill in discover().values():
        name, desc = skill.name.lower(), skill.description.lower()
        score = sum(3 for w in words if w in name) + sum(1 for w in words if w in desc)
        if score:
            scored.append((score, skill))
    if not scored:
        return f"Nenhuma skill combina com '{query}'. Tente outras palavras."
    scored.sort(key=lambda item: (-item[0], item[1].name))
    rows = "\n".join(f"- {s.name} [{s.origin}]: {s.description[:170]}" for _, s in scored[:limit])
    return f"Skills encontradas (carregue com use_skill):\n{rows}"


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
