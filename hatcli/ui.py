"""Identidade visual compartilhada."""

LOGO = r"""
 █  █  ▄▀▄  ▀█▀  ▄▀▀  █    █
 █▀▀█  █▀█   █   █    █    █
 █  █  █ █   █   ▀▄▄  █▄▄  █
""".strip("\n")

ACCENT = "#7aa2f7"
MUTED = "#6b7394"
OK = "#9ece6a"
WARN = "#e0af68"
ERR = "#f7768e"

TOOL_LABELS = {
    "run_shell": "Terminal",
    "read_file": "Ler",
    "write_file": "Escrever",
    "edit_file": "Editar",
    "save_report": "Relatório",
    "list_files": "Listar",
    "grep_files": "Buscar",
}


def tool_label(name: str) -> str:
    return TOOL_LABELS.get(name, name.removeprefix("skill_"))


def short_path(path: str, home: str) -> str:
    return "~" + path[len(home):] if path == home or path.startswith(home + "/") else path


def compact_tokens(n: int) -> str:
    """1234 -> 1,2k"""
    return f"{n / 1000:.1f}k".replace(".", ",") if n >= 1000 else str(n)
