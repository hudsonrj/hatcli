"""Área de transferência do sistema (o OSC 52 do terminal nem sempre funciona)."""
from __future__ import annotations

import os
import shutil
import subprocess

_COPY = [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"],
         ["pbcopy"], ["clip.exe"], ["clip"]]
_PASTE = [["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"],
          ["xsel", "--clipboard", "--output"], ["pbpaste"],
          ["powershell.exe", "-NoProfile", "-Command", "Get-Clipboard -Raw"]]


def _first(options: list[list[str]]) -> list[str] | None:
    for cmd in options:
        if shutil.which(cmd[0]):
            return cmd
    return None


def copy(text: str) -> bool:
    """Copia para o sistema. False se não há utilitário (aí vale só o OSC 52)."""
    cmd = _first(_COPY)
    if not cmd or not text:
        return False
    try:
        subprocess.run(cmd, input=text.encode("utf-8"), timeout=5, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def paste() -> str:
    cmd = _first(_PASTE)
    if not cmd:
        return ""
    try:
        done = subprocess.run(cmd, capture_output=True, timeout=5, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n") if done.returncode == 0 else ""


def hint() -> str:
    if os.name == "nt" or _first(_COPY):
        return ""
    return "Instale xclip, xsel ou wl-clipboard para copiar/colar com o sistema."
