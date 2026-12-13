#!/usr/bin/env bash
# =============================================================================
# hatcli - instalador para Linux e macOS
# Uso: curl -sS https://raw.githubusercontent.com/hudsonrj/hatcli/main/install.sh | bash
# =============================================================================
set -euo pipefail

HATCLI_REPO="https://github.com/hudsonrj/hatcli.git"
INSTALL_DIR="${HATCLI_INSTALL_DIR:-$HOME/.local/share/hatcli}"
VENV_DIR="$INSTALL_DIR/.venv"
BIN_TARGET="${HATCLI_BIN_DIR:-$HOME/.local/bin}"

echo "┌─────────────────────────────────────────────────────────────┐"
echo "│                    Instalando hatcli                        │"
echo "└─────────────────────────────────────────────────────────────┘"

# Detecta Python
if command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v python >/dev/null 2>&1; then
    PYTHON=python
else
    echo "ERRO: Python 3 não encontrado. Instale o Python primeiro."
    exit 1
fi

PYTHON_VERSION=$($PYTHON --version 2>&1)
echo "Usando: $PYTHON_VERSION"

# Cria diretório de instalação
mkdir -p "$INSTALL_DIR"
mkdir -p "$BIN_TARGET"

# Clona ou atualiza o repositório
if [ -d "$INSTALL_DIR/hatcli" ]; then
    echo "Atualizando instalação existente..."
    cd "$INSTALL_DIR/hatcli"
    git pull origin main
else
    echo "Clonando repositório..."
    git clone "$HATCLI_REPO" "$INSTALL_DIR/hatcli"
    cd "$INSTALL_DIR/hatcli"
fi

# Cria ambiente virtual se não existir
if [ ! -d "$VENV_DIR" ]; then
    echo "Criando ambiente virtual..."
    $PYTHON -m venv --without-pip "$VENV_DIR"
    curl -sS https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py
    "$VENV_DIR/bin/python" /tmp/get-pip.py
    rm -f /tmp/get-pip.py
fi

# Instala dependências e pacote
echo "Instalando dependências..."
"$VENV_DIR/bin/pip" install --quiet --upgrade pip
"$VENV_DIR/bin/pip" install --quiet -e .

# Cria link simbólico no PATH
ln -sf "$VENV_DIR/bin/hatcli" "$BIN_TARGET/hatcli"

echo ""
echo "┌─────────────────────────────────────────────────────────────┐"
echo "│                  Instalação concluída!                      │"
echo "└─────────────────────────────────────────────────────────────┘"
echo ""
echo "O comando 'hatcli' está disponível em: $BIN_TARGET/hatcli"
echo ""
echo "Certifique-se de que $BIN_TARGET está no seu PATH:"
echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
echo ""
echo "Configure sua chave de API:"
echo "  cp $INSTALL_DIR/hatcli/.env.example $INSTALL_DIR/hatcli/.env"
echo "  edite o arquivo .env com sua HATCLI_API_KEY"
echo ""
echo "Para usar:"
echo "  hatcli                    # abre a interface visual (TUI)"
echo "  hatcli ask \"sua pergunta\" # modo linha de comando"
echo ""
