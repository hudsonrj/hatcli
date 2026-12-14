#!/usr/bin/env bash
# hatcli - instalador para Linux e macOS
# Uso: curl -fsSL https://raw.githubusercontent.com/hudsonrj/hatcli/main/install.sh | bash
set -euo pipefail

REPO="${HATCLI_REPO:-https://github.com/hudsonrj/hatcli.git}"
DIR="${HATCLI_INSTALL_DIR:-$HOME/.local/share/hatcli}"
SRC="$DIR/hatcli"
VENV="$DIR/.venv"
BIN="${HATCLI_BIN_DIR:-$HOME/.local/bin}"
LOG="$DIR/install.log"

fail() {
    echo "falhou"
    echo "hatcli: $1" >&2
    [ -f "$LOG" ] && { tail -n 8 "$LOG" >&2; echo "Log completo: $LOG" >&2; }
    exit 1
}

mkdir -p "$DIR" "$BIN"
: > "$LOG"
printf 'Instalando hatcli... '

command -v git >/dev/null || fail "instale o git"
PY=$(command -v python3 || command -v python) || fail "instale o Python 3.9 ou mais novo"
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 9))' || fail "é preciso Python 3.9 ou mais novo"

if [ -d "$SRC/.git" ]; then
    git -C "$SRC" pull --quiet --ff-only >>"$LOG" 2>&1 || fail "não consegui atualizar o código"
else
    git clone --quiet --depth 1 "$REPO" "$SRC" >>"$LOG" 2>&1 || fail "não consegui baixar o código"
fi

if [ ! -x "$VENV/bin/python" ] || ! "$VENV/bin/python" -m pip --version >/dev/null 2>&1; then
    rm -rf "$VENV"
    if ! "$PY" -m venv "$VENV" >>"$LOG" 2>&1; then
        rm -rf "$VENV"
        command -v uv >/dev/null && uv venv --seed --python "$PY" "$VENV" >>"$LOG" 2>&1 \
            || fail "não consegui criar o ambiente Python (Debian/Ubuntu: sudo apt install python3-venv)"
    fi
fi

"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -e "$SRC" >>"$LOG" 2>&1 \
    || fail "a instalação das dependências falhou"
ln -sf "$VENV/bin/hatcli" "$BIN/hatcli"

echo "pronto"
case ":$PATH:" in
    *":$BIN:"*) echo "Rode: hatcli" ;;
    *) echo "Adicione ao PATH e rode: export PATH=\"$BIN:\$PATH\" && hatcli" ;;
esac
