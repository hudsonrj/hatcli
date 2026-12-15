#!/usr/bin/env bash
# Instala um SearXNG próprio (buscador privado) e o liga à hatcli. Sem Docker, sem root.
# Uso: scripts/install-searxng.sh [pasta] [porta]      (padrão: ~/.hatcli/searxng e 8888)
# Escuta só em 127.0.0.1. Para expor na rede interna, ponha um proxy reverso com login na frente (não exponha direto).
set -euo pipefail

DIR="${1:-$HOME/.hatcli/searxng}"
PORT="${2:-8888}"
HOST="127.0.0.1"
UNIT="hatcli-searxng"

command -v git >/dev/null || { echo "precisa do git"; exit 1; }
command -v uv >/dev/null || command -v python3.12 >/dev/null || command -v python3 >/dev/null || { echo "precisa do uv ou do Python 3.10+"; exit 1; }

mkdir -p "$DIR"
if [ -d "$DIR/src/.git" ]; then
  git -C "$DIR/src" pull -q --ff-only
else
  git clone -q --depth 1 https://github.com/searxng/searxng "$DIR/src"
fi
echo "SearXNG: $(git -C "$DIR/src" log -1 --format='%h de %ad' --date=short)"

if [ ! -x "$DIR/venv/bin/python" ]; then
  if command -v uv >/dev/null; then uv venv -q --python 3.12 "$DIR/venv"; else python3 -m venv "$DIR/venv"; fi
fi
PIP=(uv pip install -q --python "$DIR/venv/bin/python")
command -v uv >/dev/null || PIP=("$DIR/venv/bin/python" -m pip install -q)
"${PIP[@]}" -U setuptools wheel pyyaml msgspec typing_extensions
"${PIP[@]}" -r "$DIR/src/requirements.txt" -r "$DIR/src/requirements-server.txt"
(cd "$DIR/src" && "${PIP[@]}" --no-build-isolation -e .)

if [ ! -f "$DIR/settings.yml" ]; then
  umask 077
  cat > "$DIR/settings.yml" <<YML
use_default_settings: true
general:
  instance_name: "Busca interna"
  debug: false
search:
  safe_search: 0
  formats: [html, json]
server:
  bind_address: "$HOST"
  port: $PORT
  secret_key: "$(openssl rand -hex 32)"
  limiter: false
  public_instance: false
  image_proxy: false
outgoing:
  request_timeout: 6.0
  max_request_timeout: 12.0
YML
fi

START=("$DIR/venv/bin/granian" --interface wsgi --host "$HOST" --port "$PORT" --workers 1 --blocking-threads 4 searx.webapp:app)
if systemctl --user is-system-running >/dev/null 2>&1 || systemctl --user status >/dev/null 2>&1; then
  mkdir -p "$HOME/.config/systemd/user"
  cat > "$HOME/.config/systemd/user/$UNIT.service" <<UNITFILE
[Unit]
Description=SearXNG (buscador privado da hatcli)
After=network-online.target

[Service]
Environment=SEARXNG_SETTINGS_PATH=$DIR/settings.yml
WorkingDirectory=$DIR/src
ExecStart=${START[*]}
Restart=on-failure
RestartSec=5
MemoryMax=1500M
NoNewPrivileges=true

[Install]
WantedBy=default.target
UNITFILE
  systemctl --user daemon-reload
  systemctl --user enable --now "$UNIT.service"
  echo "Serviço: systemctl --user status $UNIT   (sobrevive a reinício se 'loginctl enable-linger $USER')"
else
  echo "Sem systemd de usuário. Rode manualmente:"
  echo "  SEARXNG_SETTINGS_PATH=$DIR/settings.yml ${START[*]}"
fi

for _ in $(seq 1 30); do
  curl -fs -m 3 "http://$HOST:$PORT/healthz" >/dev/null 2>&1 && break
  sleep 1
done
curl -fs -m 10 "http://$HOST:$PORT/search?q=teste&format=json" >/dev/null && echo "OK: http://$HOST:$PORT respondendo" || { echo "ERRO: o SearXNG não respondeu"; exit 1; }
echo "Ligue à hatcli com: HATCLI_SEARCH_URL=http://$HOST:$PORT  (hatcli web setup, opção 1)"
