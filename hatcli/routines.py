"""Rotinas: sequências de pedidos salvas, com passos paralelos e agendamento.

Formato (~/.hatcli/routines/<nome>.md):

    ---
    description: Revisão do dia
    mode: plan            # plan | edits | auto
    ---
    parallel:
    - procure TODOs no código
    - resuma os últimos commits
    ---
    Com base nisso, escreva um relatório. $ARGUMENTS
"""

from __future__ import annotations

import re
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import paths
from .agent_skills import NAME, _split

MODES = ("plan", "edits", "auto")


@dataclass
class Routine:
    name: str
    description: str
    mode: str
    steps: list[str]
    file: Path


def _folders() -> list[Path]:
    found = [paths.home() / "routines"]
    if paths.is_trusted():
        found.append(Path.cwd() / ".hatcli" / "routines")
    return found


def discover() -> dict[str, Routine]:
    found: dict[str, Routine] = {}
    for folder in _folders():
        for file in sorted(folder.glob("*.md")):
            meta, body = _split(file.read_text(encoding="utf-8", errors="replace"))
            steps = [s.strip() for s in re.split(r"(?m)^---\s*$", body) if s.strip()]
            mode = str(meta.get("mode", "plan"))
            if NAME.fullmatch(file.stem) and steps:
                found[file.stem] = Routine(file.stem, str(meta.get("description", "")),
                                           mode if mode in MODES else "plan", steps, file)
    return found


def get(name: str) -> Routine:
    routine = discover().get(name)
    if not routine:
        raise ValueError(f"rotina não encontrada: {name}")
    return routine


def create(name: str, prompt: str, description: str = "", mode: str = "plan") -> Path:
    if not NAME.fullmatch(name):
        raise ValueError("nome inválido: use letras minúsculas, números e hífens")
    if mode not in MODES:
        raise ValueError(f"modo inválido: {mode} (use {', '.join(MODES)})")
    file = paths.home() / "routines" / f"{name}.md"
    if file.exists():
        raise ValueError(f"a rotina '{name}' já existe: {file}")
    file.parent.mkdir(parents=True, exist_ok=True)
    description = " ".join(description.split()).replace('"', "'")
    file.write_text(f'---\ndescription: "{description}"\nmode: {mode}\n---\n{prompt.strip()}\n', encoding="utf-8")
    return file


def parallel_tasks(step: str) -> list[str]:
    head, _, rest = step.partition("\n")
    if head.strip().lower() != "parallel:":
        return []
    return [l.strip()[2:].strip() for l in rest.splitlines() if l.strip().startswith("- ")]


def run(engine, name: str, args: str = "", events=None) -> str:
    routine = get(name)
    previous = engine.permissions.mode
    engine.permissions.mode = engine.permissions.restrict(routine.mode)
    result, carried = "", ""
    try:
        for i, step in enumerate(routine.steps, 1):
            if events:
                events.notice(f"rotina {name}: passo {i}/{len(routine.steps)}")
            step = step.replace("$ARGUMENTS", args)
            if tasks := parallel_tasks(step):
                result = carried = engine.run_parallel(tasks, events)
            else:
                text = f"{step}\n\nResultados do passo anterior:\n{carried}" if carried else step
                result, carried = engine.ask(text, events), ""
            if engine.cancel.is_set():
                break
    finally:
        engine.permissions.mode = previous
    return result


# ---------------------------------------------------------------- cron
def _crontab() -> list[str]:
    result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    return result.stdout.splitlines() if result.returncode == 0 else []


def _write_crontab(lines: list[str]) -> None:
    result = subprocess.run(["crontab", "-"], input="\n".join(lines) + "\n", capture_output=True, text=True)
    if result.returncode != 0:
        raise ValueError(f"crontab recusou: {result.stderr.strip()}")


def schedule(name: str, when: str) -> str:
    get(name)
    fields = when.split()
    if len(fields) != 5 or not all(re.fullmatch(r"[\d*/,\-A-Za-z]+", f) for f in fields):
        raise ValueError('horário inválido: use 5 campos cron, ex.: "0 8 * * 1-5"')
    folder = str(Path.cwd())
    log = paths.home() / "logs" / f"{name}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    if "%" in folder + str(log) or "\n" in folder:
        raise ValueError("a pasta contém caracteres que o cron não aceita")
    boot = "import sys; sys.path=[p for p in sys.path if p]; from hatcli.cli import main; main()"
    command = (f"cd {shlex.quote(folder)} && HATCLI_HOME={shlex.quote(str(paths.home()))} "
               f"{shlex.quote(sys.executable)} -c {shlex.quote(boot)} routine run {name} "
               f">> {shlex.quote(str(log))} 2>&1")
    marker = f"# hatcli:{name}"
    lines = [l for l in _crontab() if not l.endswith(marker)]
    _write_crontab(lines + [f"{' '.join(fields)} {command} {marker}"])
    return str(log)


def unschedule(name: str) -> bool:
    lines = _crontab()
    kept = [l for l in lines if not l.endswith(f"# hatcli:{name}")]
    if len(kept) == len(lines):
        return False
    _write_crontab(kept)
    return True
