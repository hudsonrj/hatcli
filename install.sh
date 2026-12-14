#!/bin/sh
# hatcli - instalador para Linux e macOS
# Uso: curl -fsSL https://raw.githubusercontent.com/hudsonrj/hatcli/main/install.sh | sh
# (funciona também com "| bash"; o script é sh POSIX)
#
# Variáveis opcionais: HATCLI_REPO, HATCLI_REF (branch/tag), HATCLI_INSTALL_DIR,
# HATCLI_BIN_DIR, HATCLI_PYTHON
set -eu

# tudo dentro de main: se o download pelo curl for cortado no meio, nada roda pela metade
main() {
    REPO="${HATCLI_REPO:-https://github.com/hudsonrj/hatcli.git}"
    REF="${HATCLI_REF:-}"
    DIR="${HATCLI_INSTALL_DIR:-$HOME/.local/share/hatcli}"
    SRC="$DIR/hatcli"
    VENV="$DIR/.venv"
    BIN="${HATCLI_BIN_DIR:-$HOME/.local/bin}"
    LOG="$DIR/install.log"

    mkdir -p "$DIR" "$BIN"
    : > "$LOG"

    # no macOS, /usr/bin/git e /usr/bin/python3 existem mas só funcionam com as Command Line Tools
    git --version >/dev/null 2>&1 || fail "instale o git$(mac_hint)"
    PY=$(find_python) || fail "é preciso Python 3.9 ou mais novo$(mac_hint)"

    if [ -d "$SRC/.git" ]; then
        if [ -n "$REF" ]; then
            git -C "$SRC" fetch --quiet --depth 1 origin "$REF" >>"$LOG" 2>&1 \
                && git -C "$SRC" checkout --quiet -B "$REF" FETCH_HEAD >>"$LOG" 2>&1 \
                || fail "não consegui atualizar o código"
        else
            git -C "$SRC" pull --quiet --ff-only >>"$LOG" 2>&1 || fail "não consegui atualizar o código"
        fi
    else
        if [ -n "$REF" ]; then
            git clone --quiet --depth 1 --branch "$REF" "$REPO" "$SRC" >>"$LOG" 2>&1
        else
            git clone --quiet --depth 1 "$REPO" "$SRC" >>"$LOG" 2>&1
        fi || fail "não consegui baixar o código"
    fi

    if [ ! -x "$VENV/bin/python" ] || ! "$VENV/bin/python" -m pip --version >/dev/null 2>&1; then
        rm -rf "$VENV"
        if ! "$PY" -m venv "$VENV" >>"$LOG" 2>&1; then
            rm -rf "$VENV"
            { command -v uv >/dev/null 2>&1 && uv venv --seed --python "$PY" "$VENV" >>"$LOG" 2>&1; } \
                || fail "não consegui criar o ambiente Python (Debian/Ubuntu: sudo apt install python3-venv)"
        fi
    fi

    "$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -e "$SRC" >>"$LOG" 2>&1 \
        || fail "a instalação das dependências falhou"
    ln -sf "$VENV/bin/hatcli" "$BIN/hatcli"

    case ":$PATH:" in
        *":$BIN:"*) echo "hatcli instalado. Rode: hatcli" ;;
        *) echo "hatcli instalado. Adicione ao $(shell_rc): export PATH=\"$BIN:\$PATH\"" ;;
    esac
}

fail() {
    echo "hatcli: $1 (log: $LOG)" >&2
    exit 1
}

find_python() {
    for py in "${HATCLI_PYTHON:-}" python3 python; do
        [ -n "$py" ] || continue
        command -v "$py" >/dev/null 2>&1 || continue
        if "$py" -c 'import sys, venv; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
            command -v "$py"
            return 0
        fi
    done
    return 1
}

mac_hint() {
    [ "$(uname -s)" = Darwin ] && printf ' (macOS: xcode-select --install ou brew install git python)'
    return 0
}

shell_rc() {
    case "${SHELL:-}" in
        */zsh) echo "~/.zshrc" ;;
        */bash) [ "$(uname -s)" = Darwin ] && echo "~/.bash_profile" || echo "~/.bashrc" ;;
        *) echo "~/.profile" ;;
    esac
}

main "$@"
