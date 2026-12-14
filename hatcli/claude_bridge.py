"""Servidor MCP mínimo (stdio) que apresenta as ferramentas da hatcli ao CLI `claude`.

Ele só *descreve* as ferramentas: quem executa é a hatcli. O provedor claude-cli lê a
chamada no stream do `claude`, encerra o processo e devolve a chamada ao motor, que
pede permissão, executa e continua a conversa. Se, por acaso, o `claude` chegar a
chamar a ferramenta aqui, a resposta é um erro inofensivo.

Uso (feito pelo provedor): python claude_bridge.py <arquivo-com-as-ferramentas.json>
Só usa a biblioteca padrão, para rodar com qualquer Python.
"""

import json
import sys

PROTOCOL = "2025-06-18"


def main() -> None:
    with open(sys.argv[1], encoding="utf-8") as fh:
        tools = json.load(fh)
    listed = [
        {"name": t["name"], "description": t.get("description", ""),
         "inputSchema": t.get("parameters") or {"type": "object", "properties": {}}}
        for t in tools
    ]
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if "id" not in msg:  # notificação: não tem resposta
            continue
        method = msg.get("method")
        if method == "initialize":
            requested = (msg.get("params") or {}).get("protocolVersion") or PROTOCOL
            result = {"protocolVersion": requested, "capabilities": {"tools": {}},
                      "serverInfo": {"name": "hatcli", "version": "1"}}
        elif method == "tools/list":
            result = {"tools": listed}
        elif method == "tools/call":
            result = {"isError": True,
                      "content": [{"type": "text", "text": "Esta ferramenta é executada pela hatcli."}]}
        elif method == "ping":
            result = {}
        else:
            reply = {"jsonrpc": "2.0", "id": msg["id"],
                     "error": {"code": -32601, "message": f"método desconhecido: {method}"}}
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
            continue
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
